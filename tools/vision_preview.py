import cv2
import numpy as np

# =====================================================
# 1. INBUILT LAPTOP CAMERA SETUP
# =====================================================

def open_inbuilt_camera(max_index=4):
    """Finds and opens the inbuilt laptop webcam using DirectShow (CAP_DSHOW)."""
    for idx in range(max_index):
        cam = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
        if cam.isOpened():
            ret, test_frame = cam.read()
            if ret and test_frame is not None:
                cam.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                print(f"Inbuilt laptop camera opened on index {idx}")
                return cam
            cam.release()
    return None

cap = open_inbuilt_camera()

if cap is None:
    print("ERROR: Inbuilt laptop camera not found!")
    exit()

print("AGV camera started!")
print("Press Q to quit.")

# =====================================================
# 2. GREEN TAPE CONFIGURATION
# =====================================================

LOWER_GREEN = np.array([63, 45, 15])
UPPER_GREEN = np.array([83, 255, 255])

clahe = cv2.createCLAHE(
    clipLimit=2.0,
    tileGridSize=(8, 8)
)

kernel = np.ones((5, 5), np.uint8)
MIN_CONTOUR_AREA = 150
STEERING_THRESHOLD = 25

# =====================================================
# 3. ARUCO CONFIGURATION
# =====================================================

aruco_dict = cv2.aruco.getPredefinedDictionary(
    cv2.aruco.DICT_4X4_50
)

parameters = cv2.aruco.DetectorParameters()
parameters.adaptiveThreshWinSizeMin = 3
parameters.adaptiveThreshWinSizeMax = 23
parameters.adaptiveThreshWinSizeStep = 10
parameters.minMarkerPerimeterRate = 0.02
parameters.maxMarkerPerimeterRate = 4.0

aruco_detector = cv2.aruco.ArucoDetector(
    aruco_dict,
    parameters
)

COMMANDS = {
    0: "STOP",
    1: "START",
    2: "TURN LEFT",
    3: "TURN RIGHT",
    4: "SLOW DOWN"
}

previous_cx = None

# =====================================================
# 4. MAIN CAMERA LOOP (FULL-SCREEN SIMULTANEOUS)
# =====================================================

while True:

    ret, frame = cap.read()

    if not ret:
        print("Camera frame unavailable!")
        break

    height, width = frame.shape[:2]

    # =================================================
    # 5. FULL-SCREEN ARUCO DETECTION
    # =================================================

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    corners, ids, _ = aruco_detector.detectMarkers(gray)

    if ids is not None:
        cv2.aruco.drawDetectedMarkers(frame, corners, ids)

        for i, marker_id in enumerate(ids.flatten()):
            marker_corners = corners[i][0]
            marker_cx = int(np.mean(marker_corners[:, 0]))
            marker_cy = int(np.mean(marker_corners[:, 1]))

            action = COMMANDS.get(int(marker_id), "UNKNOWN MARKER")

            cv2.putText(
                frame,
                f"ID {marker_id}: {action}",
                (int(marker_corners[0][0]), max(25, int(marker_corners[0][1]) - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 0, 255),
                2
            )

            cv2.putText(
                frame,
                f"ARUCO ID: {marker_id} - {action}",
                (20, 125 + i * 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 0, 255),
                2
            )

            cv2.circle(
                frame,
                (marker_cx, marker_cy),
                5,
                (255, 0, 255),
                -1
            )
    else:
        cv2.putText(
            frame,
            "NO ARUCO MARKER",
            (20, 125),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255),
            2
        )

    # =================================================
    # 6. FULL-SCREEN GREEN TAPE DETECTION
    # =================================================

    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    v = clahe.apply(v)
    enhanced_hsv = cv2.merge((h, s, v))

    mask = cv2.inRange(enhanced_hsv, LOWER_GREEN, UPPER_GREEN)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(
        mask,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    candidates = []
    for c in contours:
        area = cv2.contourArea(c)
        if area < MIN_CONTOUR_AREA:
            continue

        M = cv2.moments(c)
        if M["m00"] == 0:
            continue

        cx = int(M["m10"] / M["m00"])
        cy = int(M["m01"] / M["m00"])

        _, y, _, ch = cv2.boundingRect(c)
        bottom_y = y + ch
        bottom_weight = 0.5 + 0.5 * (bottom_y / float(height))

        score = area * bottom_weight
        if previous_cx is not None:
            dist = abs(cx - previous_cx)
            score *= 1.0 / (1.0 + dist / 150.0)

        candidates.append((score, area, cx, cy, c))

    if candidates:
        _, area, cx, cy, largest_contour = max(candidates, key=lambda item: item[0])
        previous_cx = cx

        cv2.drawContours(
            frame,
            [largest_contour],
            -1,
            (0, 255, 0),
            3
        )

        cv2.circle(
            frame,
            (cx, cy),
            8,
            (0, 0, 255),
            -1
        )

        error = cx - (width // 2)

        if error < -STEERING_THRESHOLD:
            steering = "LEFT"
        elif error > STEERING_THRESHOLD:
            steering = "RIGHT"
        else:
            steering = "STRAIGHT"

        cv2.line(
            frame,
            (width // 2, cy),
            (cx, cy),
            (0, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"STEERING: {steering} ({error:+d} px)",
            (20, 45),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"Area: {int(area)}  Centroid: ({cx}, {cy})",
            (20, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 0),
            2
        )
    else:
        cv2.putText(
            frame,
            "GREEN PATH NOT FOUND",
            (20, 45),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 0, 255),
            2
        )

    # Full-height vertical center reference line
    cv2.line(
        frame,
        (width // 2, 0),
        (width // 2, height),
        (255, 255, 0),
        1
    )

    # =================================================
    # 7. DISPLAY WINDOWS
    # =================================================

    cv2.imshow("AGV - FULL SCREEN GREEN TAPE + ARUCO", frame)
    cv2.imshow("Green Tape Mask", mask)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# =====================================================
# 8. RELEASE CAMERA
# =====================================================

cap.release()
cv2.destroyAllWindows()

print("AGV vision system stopped.")