import cv2
import numpy as np
import sys

print("Attempting to open webcam...")

# Try different camera indices
cap = None
for camera_index in [ 1, 2]:
    print(f"Trying camera index {camera_index}...")
    cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)  # Using DirectShow for Windows
    
    if cap.isOpened():
        # Test if we can actually read a frame
        ret, test_frame = cap.read()
        if ret:
            print(f"Success! Using camera index {camera_index}")
            break
        else:
            cap.release()
            cap = None
    else:
        cap = None

if cap is None or not cap.isOpened():
    print("Error: Could not open any webcam")
    print("\nTroubleshooting:")
    print("1. Make sure your webcam is connected")
    print("2. Close any other programs using the webcam (Zoom, Teams, etc.)")
    print("3. Check if your antivirus is blocking camera access")
    sys.exit(1)

# Yellow color range in HSV
YELLOW_LOWER = np.array([20, 100, 100])
YELLOW_UPPER = np.array([35, 255, 255])

# Set camera properties
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_FPS, 30)

print("Webcam started successfully!")
print("Press 'q' to quit")
print("\nPositioning tips:")
print("- Have one person with yellow object stand far back")
print("- Have another person with yellow object stand close")
print("- Watch the mesh window to see depth detection")

frame_count = 0

while True:
    ret, frame = cap.read()
    
    if not ret:
        print(f"Warning: Could not read frame {frame_count}")
        continue
    
    frame_count += 1
    
    # Convert to HSV
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    
    # Create mask for yellow
    mask = cv2.inRange(hsv, YELLOW_LOWER, YELLOW_UPPER)
    
    # Apply morphological operations to reduce noise
    kernel = np.ones((5,5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    
    # Apply mask to original frame
    result = cv2.bitwise_and(frame, frame, mask=mask)
    
    # Highlight yellow in original frame
    frame_highlight = frame.copy()
    frame_highlight[mask > 0] = [0, 255, 255]  # Yellow in BGR
    
    # Create 3D mesh visualization
    h, w = mask.shape
    grid_size = 40
    cell_h = h // grid_size
    cell_w = w // grid_size
    
    # Create mesh canvas (dark background)
    mesh_vis = np.zeros((h, w, 3), dtype=np.uint8)
    mesh_vis[:] = (20, 20, 20)  # Dark gray background
    
    max_intensity = 0
    
    # Draw grid and depth visualization
    for i in range(grid_size):
        for j in range(grid_size):
            y_start = i * cell_h
            y_end = min((i + 1) * cell_h, h)
            x_start = j * cell_w
            x_end = min((j + 1) * cell_w, w)
            
            cell = mask[y_start:y_end, x_start:x_end]
            intensity = np.sum(cell) / (cell.size * 255) if cell.size > 0 else 0
            
            if intensity > 0:
                max_intensity = max(max_intensity, intensity)
                
                # Draw filled rectangle with intensity
                color_val = int(intensity * 255)
                cv2.rectangle(mesh_vis, (x_start, y_start), (x_end, y_end), 
                            (0, color_val, color_val), -1)
                
                # Draw depth indicator (line length based on intensity and position)
                center_x = x_start + cell_w // 2
                center_y = y_start + cell_h // 2
                
                # Simulate depth: top = far, bottom = close
                depth_factor = (grid_size - i) / grid_size
                depth = int(intensity * depth_factor * 40)
                
                # Draw 3D-like line
                cv2.line(mesh_vis, (center_x, center_y), 
                        (center_x - depth//2, center_y - depth), (0, 255, 255), 2)
                
                # Add a circle at the tip
                cv2.circle(mesh_vis, (center_x - depth//2, center_y - depth), 
                          3, (255, 255, 0), -1)
            
            # Draw grid lines
            cv2.rectangle(mesh_vis, (x_start, y_start), (x_end, y_end), 
                        (80, 80, 80), 1)
    
    # Calculate stats
    total_pixels = mask.size
    yellow_pixels = np.count_nonzero(mask)
    percentage = (yellow_pixels / total_pixels) * 100
    
    # Add text overlay with background
    def put_text_with_bg(img, text, pos, font_scale=0.6):
        font = cv2.FONT_HERSHEY_SIMPLEX
        thickness = 2
        text_size = cv2.getTextSize(text, font, font_scale, thickness)[0]
        cv2.rectangle(img, (pos[0]-5, pos[1]-text_size[1]-5), 
                     (pos[0]+text_size[0]+5, pos[1]+5), (0, 0, 0), -1)
        cv2.putText(img, text, pos, font, font_scale, (0, 255, 0), thickness)
    
    put_text_with_bg(frame_highlight, f'Yellow Pixels: {yellow_pixels:,}', (10, 30))
    put_text_with_bg(frame_highlight, f'Coverage: {percentage:.2f}%', (10, 60))
    put_text_with_bg(frame_highlight, f'Frame: {frame_count}', (10, 90))
    
    put_text_with_bg(mesh_vis, '3D Depth Mesh', (10, 30))
    put_text_with_bg(mesh_vis, 'Top = Far | Bottom = Close', (10, 60))
    
    # Show windows
    cv2.imshow('1. Yellow Detection', frame_highlight)
    cv2.imshow('2. Mask', mask)
    cv2.imshow('3. Result', result)
    cv2.imshow('4. 3D Mesh', mesh_vis)
    
    # Press 'q' to quit
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break

# Cleanup
cap.release()
cv2.destroyAllWindows()
print(f"\nProgram closed. Total frames processed: {frame_count}")