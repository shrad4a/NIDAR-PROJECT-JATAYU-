# realtimesticher.py

import cv2
import numpy as np

# --- 1. FEATURE DETECTION AND HOMOGRAPHY CALCULATION ---
def calculate_homography(frame1, frame2):
    """
    Calculates the homography matrix to warp frame2 onto frame1.
    """
    # Use ORB Detector - it's fast and license-free
    orb = cv2.ORB_create(nfeatures=2000)

    # Find the keypoints and descriptors with ORB
    keypoints1, descriptors1 = orb.detectAndCompute(frame1, None)
    keypoints2, descriptors2 = orb.detectAndCompute(frame2, None)

    # Use Brute-Force Matcher
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    matches = bf.match(descriptors1, descriptors2)

    # Sort them in the order of their distance (best matches first)
    matches = sorted(matches, key=lambda x: x.distance)

    # Keep only the best matches
    good_matches = matches[:int(len(matches)*0.15)]
    print(f"Found {len(good_matches)} good matches for calibration.")

    # Need at least 4 matches to find a homography
    if len(good_matches) > 10:
        src_pts = np.float32([keypoints1[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
        dst_pts = np.float32([keypoints2[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)

        H, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
        return H, good_matches
    else:
        print("Not enough matches were found - cannot calculate homography.")
        return None, None

# --- 2. MAIN VIDEO STITCHING LOGIC ---
if _name_ == '_main_':
    # Define camera indices (0 for built-in, 1 for external)
# Define camera indices (0 for built-in, 1 for external)
    LAPTOP_CAM_INDEX = 0
    EXTERNAL_CAM_INDEX = 1

    cap_left = cv2.VideoCapture(LAPTOP_CAM_INDEX, cv2.CAP_DSHOW)
    cap_right = cv2.VideoCapture(EXTERNAL_CAM_INDEX, cv2.CAP_DSHOW)

    # --- ADD THESE LINES TO FIX THE CRASH ---
    # Set a common resolution for both cameras
    DESIRED_WIDTH = 700
    DESIRED_HEIGHT = 480
    cap_left.set(cv2.CAP_PROP_FRAME_WIDTH, DESIRED_WIDTH)
    cap_left.set(cv2.CAP_PROP_FRAME_HEIGHT, DESIRED_HEIGHT)
    cap_right.set(cv2.CAP_PROP_FRAME_WIDTH, DESIRED_WIDTH)
    cap_right.set(cv2.CAP_PROP_FRAME_HEIGHT, DESIRED_HEIGHT)
    # ----------------------------------------

    print("Allowing cameras to initialize...")
    cv2.waitKey(2000) # Wait for 2 seconds

    if not cap_left.isOpened() or not cap_right.isOpened():
        print("Error: Could not open one or both cameras. Check indices.")
        exit()
 
    print("Cameras opened successfully.")
    print("---------------------------------------------------------")
    print("Position your cameras with significant overlap (30-50%).")
    print("Point them at a scene with plenty of visual detail.")
    print("Press 'c' to capture calibration frames and compute the stitch.")
    print("Press 'q' to quit.")
    print("---------------------------------------------------------")
    
    H = None # Homography Matrix

    while True:
        ret_left, frame_left = cap_left.read()
        ret_right, frame_right = cap_right.read()

        if not ret_left or not ret_right:
            print("Error: Dropped a frame.")
            break

        # Display individual feeds before calibration
        if H is None:
            combined_view = np.hstack((frame_left, frame_right))
            cv2.imshow('Camera Feeds - Press "c" to Calibrate', combined_view)

        # Perform real-time stitching after calibration
        else:
            h_left, w_left = frame_left.shape[:2]
            warped_right_frame = cv2.warpPerspective(frame_right, H, (w_left + frame_right.shape[1], h_left))
            
            stitched_frame = np.zeros((h_left, w_left + frame_right.shape[1], 3), dtype="uint8")
            stitched_frame[0:h_left, 0:w_left] = frame_left
            
            mask = warped_right_frame > 0
            stitched_frame[mask] = warped_right_frame[mask]
            
            # Crop black padding for cleaner display
            non_black_pixels = np.any(stitched_frame, axis=2)
            x_min, x_max = np.where(np.any(non_black_pixels, axis=0))[0][[0, -1]]
            y_min, y_max = np.where(np.any(non_black_pixels, axis=1))[0][[0, -1]]
            
            cv2.imshow('Stitched Video Feed', stitched_frame[y_min:y_max, x_min:x_max])

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('c') and H is None:
            print("Calibrating...")
            gray_left = cv2.cvtColor(frame_left, cv2.COLOR_BGR2GRAY)
            gray_right = cv2.cvtColor(frame_right, cv2.COLOR_BGR2GRAY)
            
            H, matches = calculate_homography(gray_left, gray_right)
            if H is not None:
                print("Calibration successful! Starting stitched feed.")
                cv2.destroyWindow('Camera Feeds - Press "c" to Calibrate')
            else:
                print("Calibration failed. Please reposition cameras and try again.")
    
    print("Exiting...")
    cap_left.release()
    cap_right.release()
    cv2.destroyAllWindows()