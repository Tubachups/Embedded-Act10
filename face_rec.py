import cv2
import face_recognition
import pickle
import numpy as np
import os
from imutils import paths
import RPi.GPIO as GPIO
import threading
import time

class FaceRecognitionHandler:
    def __init__(self, encodings_path="facial_recognition/encodings.pickle"):
        """Initialize face recognition handler"""
        self.encodings_path = encodings_path
        self.dataset_path = "facial_recognition/dataset"
        self.known_face_encodings = []
        self.known_face_names = []
        self.cv_scaler = 6  # Scale factor for performance
        self.face_locations = []
        self.face_names = []
        self.tolerance = 0.45  # Face recognition tolerance
        
        # Buzzer configuration
        self.buzzer_pin = 21
        self.buzzer_active = False
        self.buzzer_lock = threading.Lock()
        self.last_buzz_time = 0
        self.buzz_cooldown = 2.0  # Seconds between buzzes
        
        self._setup_gpio()
        self.load_encodings()
    
    def _setup_gpio(self):
        """Setup GPIO for buzzer"""
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        GPIO.setup(self.buzzer_pin, GPIO.OUT)
        GPIO.output(self.buzzer_pin, GPIO.LOW)
    
    def load_encodings(self):
        """Load pre-trained face encodings from pickle file"""
        print("[INFO] Loading face encodings...")
        try:
            with open(self.encodings_path, "rb") as f:
                data = pickle.loads(f.read())
            self.known_face_encodings = data["encodings"]
            self.known_face_names = data["names"]
            print(f"[INFO] Loaded {len(self.known_face_names)} face encodings")
        except FileNotFoundError:
            print("[WARNING] encodings.pickle not found. Face recognition disabled.")
            self.known_face_encodings = []
            self.known_face_names = []
    
    def is_enabled(self):
        """Check if face recognition is enabled (encodings loaded)"""
        return len(self.known_face_encodings) > 0
    
    def _activate_buzzer(self, duration=0.5, beeps=3):
        """Activate buzzer in a separate thread"""
        def buzz():
            with self.buzzer_lock:
                if self.buzzer_active:
                    return
                self.buzzer_active = True
            
            try:
                for _ in range(beeps):
                    GPIO.output(self.buzzer_pin, GPIO.HIGH)
                    time.sleep(duration / (beeps * 2))
                    GPIO.output(self.buzzer_pin, GPIO.LOW)
                    time.sleep(duration / (beeps * 2))
            finally:
                GPIO.output(self.buzzer_pin, GPIO.LOW)
                with self.buzzer_lock:
                    self.buzzer_active = False
        
        threading.Thread(target=buzz, daemon=True).start()
    
    def check_unknown_faces(self):
        """Check if any unknown faces are detected and trigger buzzer"""
        current_time = time.time()
        
        if "Unknown" in self.face_names:
            if current_time - self.last_buzz_time >= self.buzz_cooldown:
                self.last_buzz_time = current_time
                self._activate_buzzer(duration=0.6, beeps=3)
                return True
        return False
    
    def get_detection_status(self):
        """Get current detection status for notifications"""
        unknown_count = self.face_names.count("Unknown")
        known_faces = [name for name in self.face_names if name != "Unknown"]
        
        return {
            "unknown_count": unknown_count,
            "known_faces": known_faces,
            "alert": unknown_count > 0
        }
    
    def process_frame(self, frame):
        """Process frame for face recognition"""
        # Resize frame for faster processing
        resized_frame = cv2.resize(frame, (0, 0), fx=(1/self.cv_scaler), fy=(1/self.cv_scaler))
        
        # Convert BGR to RGB
        rgb_resized_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
        
        # Find faces and encodings
        self.face_locations = face_recognition.face_locations(rgb_resized_frame)
        face_encodings = face_recognition.face_encodings(rgb_resized_frame, self.face_locations)
        
        self.face_names = []
        for face_encoding in face_encodings:
            matches = face_recognition.compare_faces(self.known_face_encodings, face_encoding)
            name = "Unknown"
            
            if len(self.known_face_encodings) > 0:
                face_distances = face_recognition.face_distance(self.known_face_encodings, face_encoding)
                best_match_index = np.argmin(face_distances)
                
                if face_distances[best_match_index] < self.tolerance:
                    name = self.known_face_names[best_match_index]
            
            self.face_names.append(name)
        
        # Check for unknown faces and trigger buzzer
        self.check_unknown_faces()
    
    def draw_face_boxes(self, frame):
        """Draw boxes and labels on detected faces"""
        for (top, right, bottom, left), name in zip(self.face_locations, self.face_names):
            # Scale back up face locations
            top *= self.cv_scaler
            right *= self.cv_scaler
            bottom *= self.cv_scaler
            left *= self.cv_scaler
            
            # Use red for unknown, green for known
            color = (0, 0, 255) if name == "Unknown" else (0, 255, 0)
            
            # Draw rectangle around face
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            
            # Draw label background
            cv2.rectangle(frame, (left - 3, top - 35), (right + 3, top), color, cv2.FILLED)
            
            # Draw name text
            font = cv2.FONT_HERSHEY_DUPLEX
            cv2.putText(frame, name, (left + 6, top - 6), font, 1.0, (255, 255, 255), 2)
        
        return frame
    
    # ...existing code...
    
    def capture_headshot(self, frame, person_name):
        """Capture and save a headshot for a person"""
        # Create person folder if it doesn't exist
        person_folder = os.path.join(self.dataset_path, person_name)
        os.makedirs(person_folder, exist_ok=True)
        
        # Get next photo number
        existing_files = [f for f in os.listdir(person_folder) if f.endswith('.jpg')]
        photo_count = len(existing_files) + 1
        
        # Save the photo
        filename = f"{person_name}_{photo_count:04d}.jpg"
        filepath = os.path.join(person_folder, filename)
        
        success = cv2.imwrite(filepath, frame)
        return success, filepath, photo_count
    
    def train_model(self):
        """Train the face recognition model from dataset images"""
        print("[INFO] Starting model training...")
        image_paths = list(paths.list_images(self.dataset_path))
        
        if not image_paths:
            return False, "No images found in dataset"
        
        known_encodings = []
        known_names = []
        
        for (i, image_path) in enumerate(image_paths):
            print(f"[INFO] Processing image {i + 1}/{len(image_paths)}")
            name = image_path.split(os.path.sep)[-2]
            
            image = cv2.imread(image_path)
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            boxes = face_recognition.face_locations(rgb, model="hog")
            encodings = face_recognition.face_encodings(rgb, boxes)
            
            for encoding in encodings:
                known_encodings.append(encoding)
                known_names.append(name)
        
        # Save encodings
        data = {"encodings": known_encodings, "names": known_names}
        with open(self.encodings_path, "wb") as f:
            f.write(pickle.dumps(data))
        
        # Reload encodings
        self.known_face_encodings = known_encodings
        self.known_face_names = known_names
        
        print(f"[INFO] Training complete. {len(known_names)} encodings saved.")
        return True, f"Trained with {len(known_names)} face encodings"
    
    def get_registered_people(self):
        """Get list of registered people"""
        if not os.path.exists(self.dataset_path):
            return []
        return [d for d in os.listdir(self.dataset_path) 
                if os.path.isdir(os.path.join(self.dataset_path, d))]
    
    def cleanup(self):
        """Cleanup GPIO on exit"""
        GPIO.output(self.buzzer_pin, GPIO.LOW)
        GPIO.cleanup()