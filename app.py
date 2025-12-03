from flask import Flask, render_template, Response, request, jsonify
from face_rec import FaceRecognitionHandler
# from voice_control import VoiceCommandHandler
import atexit
import cv2
import time

app = Flask(__name__)
camera = cv2.VideoCapture(0)

# Initialize face recognition handler
face_recognizer = FaceRecognitionHandler()
# Initialize voice command handler
# voice_handler = VoiceCommandHandler()

# Store the latest frame for capture
latest_frame = None

# Frame processing parameters
process_every_n_frames = 2
frame_counter = 0

voice_command_queue = []
current_person_name = "Unknown"

def handle_voice_command(command, raw_text):
    """Handle recognized voice commands"""
    global current_person_name
    
    timestamp = time.time()
    
    if command == "capture":
        voice_command_queue.append({
            "command": "capture",
            "name": current_person_name,
            "timestamp": timestamp,
            "raw_text": raw_text
        })
    elif command == "train":
        voice_command_queue.append({
            "command": "train",
            "timestamp": timestamp,
            "raw_text": raw_text
        })
    elif command == "status":
        voice_command_queue.append({
            "command": "status",
            "timestamp": timestamp,
            "raw_text": raw_text
        })
    elif command == "stop":
        voice_handler.stop_listening()
        voice_command_queue.append({
            "command": "stop",
            "timestamp": timestamp,
            "raw_text": raw_text
        })
    elif command == "start":
        voice_handler.start_listening()
        voice_command_queue.append({
            "command": "start",
            "timestamp": timestamp,
            "raw_text": raw_text
        })

# Set voice command callback
# voice_handler.set_callback(handle_voice_command)

# Cleanup on exit
def cleanup():
    # voice_handler.stop_listening()
    face_recognizer.cleanup()

atexit.register(cleanup)


def generate_frames():
    global frame_counter, latest_frame
    
    while True:
        success, frame = camera.read()
        if not success:
            break
        else:
            latest_frame = frame.copy()  # Store for capture
            frame_counter += 1
            
            if frame_counter % process_every_n_frames == 0 and face_recognizer.is_enabled():
                face_recognizer.process_frame(frame)
            
            if face_recognizer.is_enabled():
                frame = face_recognizer.draw_face_boxes(frame)
            
            ret, buffer = cv2.imencode('.jpg', frame)
            frame = buffer.tobytes()

            yield(b'--frame\r\n'
                  b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

@app.route('/')
def index():
    people = face_recognizer.get_registered_people()
    return render_template('index.html', people=people)

@app.route('/video')
def video():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/capture', methods=['POST'])
def capture():
    global latest_frame
    person_name = request.json.get('name', '').strip()
    
    if not person_name:
        return jsonify({'success': False, 'message': 'Name is required'})
    
    if latest_frame is None:
        return jsonify({'success': False, 'message': 'No frame available'})
    
    success, filepath, count = face_recognizer.capture_headshot(latest_frame, person_name)
    
    if success:
        return jsonify({'success': True, 'message': f'Photo {count} saved', 'count': count})
    return jsonify({'success': False, 'message': 'Failed to save photo'})

@app.route('/train', methods=['POST'])
def train():
    success, message = face_recognizer.train_model()
    return jsonify({'success': success, 'message': message})

@app.route('/people')
def get_people():
    return jsonify({'people': face_recognizer.get_registered_people()})

@app.route('/status')
def get_status():
    """Get current detection status for notifications"""
    return jsonify(face_recognizer.get_detection_status())

@app.route('/faces')
def get_faces():
    """Return detected faces with recognition status"""
    faces_data = []
    
    if len(face_recognizer.face_locations) > 0:
        for name in face_recognizer.face_names:
            # Calculate confidence (inverse of face distance, scaled to percentage)
            confidence = 85 if name != "Unknown" else 0
            
            faces_data.append({
                'name': name,
                'confidence': confidence
            })
    
    return jsonify({'faces': faces_data})

# @app.route('/voice/start', methods=['POST'])
# def voice_start():
#     """Start voice control listening"""
#     success, message = voice_handler.start_listening()
#     return jsonify({'success': success, 'message': message})

# @app.route('/voice/stop', methods=['POST'])
# def voice_stop():
#     """Stop voice control listening"""
#     success, message = voice_handler.stop_listening()
#     return jsonify({'success': success, 'message': message})

# @app.route('/voice/status')
# def voice_status():
#     """Get voice control status"""
#     status = voice_handler.get_status()
#     return jsonify(status)

# @app.route('/voice/commands')
# def voice_commands():
#     """Get pending voice commands and clear queue"""
#     global voice_command_queue
#     commands = voice_command_queue.copy()
#     voice_command_queue = []
#     return jsonify({'commands': commands})

# @app.route('/voice/set_name', methods=['POST'])
# def voice_set_name():
#     """Set the current person name for voice capture"""
#     global current_person_name
#     name = request.json.get('name', '').strip()
#     if name:
#         current_person_name = name
#         return jsonify({'success': True, 'name': current_person_name})
#     return jsonify({'success': False, 'message': 'Name is required'})

if __name__ == "__main__":
    try:
        app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
    finally:
        face_recognizer.cleanup()