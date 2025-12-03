import cv2
import os
from datetime import datetime
import time

# Change this to the name of the person you're photographing
PERSON_NAME = "TubaJL"  

def create_folder(name):
    dataset_folder = "dataset"
    if not os.path.exists(dataset_folder):
        os.makedirs(dataset_folder)
    
    person_folder = os.path.join(dataset_folder, name)
    if not os.path.exists(person_folder):
        os.makedirs(person_folder)
    return person_folder

def get_next_photo_number(folder, name):
    """Find the highest existing photo number to continue from"""
    existing_files = [f for f in os.listdir(folder) if f.startswith(name) and f.endswith('.jpg')]
    if not existing_files:
        return 1
    
    # Extract numbers from existing filenames
    numbers = []
    for f in existing_files:
        try:
            # Extract number from filename like "TubaJL_0025.jpg"
            num_str = f.split('_')[1].split('.')[0]
            numbers.append(int(num_str))
        except:
            continue
    
    return max(numbers) + 1 if numbers else 1

def capture_photos(name):
    folder = create_folder(name)
    
    # Initialize the USB webcam
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not cap.isOpened():
        print("Error: Could not open webcam.")
        return

    # Start from next available number
    photo_count = get_next_photo_number(folder, name) - 1
    total_captured = 0
    
    print(f"\n{'='*50}")
    print(f"Taking photos for {name}")
    print(f"Existing photos: {photo_count}")
    print(f"{'='*50}")
    print("\nControls:")
    print("  SPACE - Capture photo")
    print("  'q'   - Quit and save")
    print(f"{'='*50}\n")
    
    last_capture_time = 0
    min_capture_interval = 0.3  # Minimum 300ms between captures
    
    while True:
        ret, frame = cap.read()
        if not ret or frame is None:
            print("Warning: Failed to grab frame.")
            continue

        # Add overlay with photo count
        display_frame = frame.copy()
        cv2.putText(display_frame, f"Photos: {total_captured}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(display_frame, "Press SPACE to capture", (10, display_frame.shape[0] - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        cv2.imshow('Capture', display_frame)
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord(' '):
            # Prevent rapid multiple captures
            current_time = time.time()
            if current_time - last_capture_time < min_capture_interval:
                print("Too fast! Wait a moment...")
                continue
            
            photo_count += 1
            total_captured += 1
            
            # Use zero-padded counter for consistent sorting
            filename = f"{name}_{photo_count:04d}.jpg"
            filepath = os.path.join(folder, filename)
            
            # Save the photo
            success = cv2.imwrite(filepath, frame)
            
            if success:
                print(f"✓ Photo {total_captured} saved: {filename}")
                last_capture_time = current_time
            else:
                print(f"✗ Failed to save photo {total_captured}")
                photo_count -= 1  # Rollback counter
                total_captured -= 1
        
        elif key == ord('q'):
            break
    
    # Clean up
    cap.release()
    cv2.destroyAllWindows()
    
    print(f"\n{'='*50}")
    print(f"Photo capture completed!")
    print(f"Total photos captured: {total_captured}")
    print(f"All photos saved in: {folder}")
    print(f"{'='*50}\n")

if __name__ == "__main__":
    capture_photos(PERSON_NAME)