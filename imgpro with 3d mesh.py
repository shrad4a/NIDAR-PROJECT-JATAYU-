import cv2
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.animation import FuncAnimation

# Yellow color range in HSV
YELLOW_LOWER = np.array([20, 100, 100])
YELLOW_UPPER = np.array([35, 255, 255])

# Initialize webcam
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# Create figure for 3D mesh
fig = plt.figure(figsize=(15, 6))
ax1 = fig.add_subplot(121)
ax2 = fig.add_subplot(122, projection='3d')

def create_depth_mesh(mask, grid_size=20):
    """Create 3D mesh from detection mask"""
    h, w = mask.shape
    cell_h = h // grid_size
    cell_w = w // grid_size
    
    X = np.arange(0, grid_size)
    Y = np.arange(0, grid_size)
    X, Y = np.meshgrid(X, Y)
    Z = np.zeros((grid_size, grid_size))
    
    # Calculate depth for each grid cell
    for i in range(grid_size):
        for j in range(grid_size):
            y_start = i * cell_h
            y_end = min((i + 1) * cell_h, h)
            x_start = j * cell_w
            x_end = min((j + 1) * cell_w, w)
            
            cell = mask[y_start:y_end, x_start:x_end]
            # Depth based on detection intensity and position
            intensity = np.sum(cell) / (cell.size * 255)
            depth_factor = 1 - (i / grid_size)  # Closer to top = further
            Z[i, j] = intensity * depth_factor * 10
    
    return X, Y, Z

def update_frame(frame_num):
    ret, frame = cap.read()
    if not ret:
        return
    
    # Convert to HSV
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    
    # Create mask for yellow
    mask = cv2.inRange(hsv, YELLOW_LOWER, YELLOW_UPPER)
    
    # Apply mask to original frame
    result = cv2.bitwise_and(frame, frame, mask=mask)
    
    # Add yellow highlight
    frame_with_yellow = frame.copy()
    frame_with_yellow[mask > 0] = [0, 255, 255]  # Yellow in BGR
    
    # Calculate stats
    total_pixels = mask.size
    yellow_pixels = np.count_nonzero(mask)
    percentage = (yellow_pixels / total_pixels) * 100
    
    # Display frame with detection
    ax1.clear()
    ax1.imshow(cv2.cvtColor(frame_with_yellow, cv2.COLOR_BGR2RGB))
    ax1.set_title(f'Yellow Detection\nPixels: {yellow_pixels:,} ({percentage:.2f}%)')
    ax1.axis('off')
    
    # Create and display 3D mesh
    X, Y, Z = create_depth_mesh(mask)
    
    ax2.clear()
    ax2.plot_surface(X, Y, Z, cmap='YlOrRd', alpha=0.8, 
                     edgecolor='yellow', linewidth=0.5)
    ax2.set_title('3D Depth Mesh')
    ax2.set_xlabel('X')
    ax2.set_ylabel('Y (Depth)')
    ax2.set_zlabel('Detection Intensity')
    ax2.set_zlim(0, 10)
    ax2.view_init(elev=30, azim=45)
    
    # Also show in separate windows
    cv2.imshow('Original', frame)
    cv2.imshow('Yellow Mask', mask)
    cv2.imshow('Detection Result', result)

# Animation
ani = FuncAnimation(fig, update_frame, interval=30, cache_frame_data=False)

plt.tight_layout()
plt.show()

# Cleanup
cap.release()
cv2.destroyAllWindows()