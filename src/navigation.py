
import cv2
import numpy as np
import serial
import time

# ==========================================
# 1. SETTINGS
# ==========================================

SERIAL_PORT = "COM5"
BAUD_RATE = 115200
CAMERA_INDEX = 0

BASE_SPEED = 130
KP = 0.4
MAX_TURN = 80

MIN_CONTOUR_AREA = 100

# Green tape HSV range
LOWER_GREEN = np.array([63, 45, 15])
UPPER_GREEN = np.array([83, 255, 255])

# ArUco dictionary
ARUCO_DICT = cv2.aruco.getPredefinedDictionary(
    cv2.aruco.DICT_4X4_50
)

ARUCO_PARAMETERS = cv2.aruco.DetectorParameters()
ARUCO_DETECTOR = cv2.aruco.ArucoDetector(
    ARUCO_DICT, ARUCO_PARAMETERS
)

MARKER_ACTIONS = {
    0: "START",
    1: "STOP",
    2: "TURN LEFT",
    3: "TURN RIGHT",
    4: "SLOW DOWN"
}

# ==========================================
# 2. ARDUINO CONNECTION
# ==========================================

print("Connecting to Arduino...")

ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
time.sleep(2)

print("Arduino connected!")

def stop_motors():
    ser.write(b"0,0\n")

def send_motors(left, right):
    left = int(np.clip(left, 0, 255))
    right = int(np.clip(right, 0, 255))

    ser.write(f"{left},{right}\n".encode())


# ==========================================
# 3. CAMERA
# ==========================================

cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_MSMF)

if not cap.isOpened():
    print("ERROR: Camera not detected!")
    ser.close()
    raise SystemExit

print("Camera connected!")
print("Press Q to stop the AGV.")


# ==========================================
# 4. GREEN LANE DETECTION
# ==========================================

def detect_lane(frame):

    height, width = frame.shape[:2]

    # Convert to HSV
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Improve brightness consistency
    h, s, v = cv2.split(hsv)

    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    v = clahe.apply(v)

    enhanced_hsv = cv2.merge([h, s, v])

    # Green mask
    mask = cv2.inRange(
        enhanced_hsv,
        LOWER_GREEN,
        UPPER_GREEN
    )

    # Remove noise
    kernel = np.ones((5, 5), np.uint8)

    mask = cv2.morphologyEx(
        mask, cv2.MORPH_OPEN, kernel
    )

    mask = cv2.morphologyEx(
        mask, cv2.MORPH_CLOSE, kernel
    )

    # Find contours
    contours, _ = cv2.findContours(
        mask,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    valid_contours = [
        c for c in contours
        if cv2.contourArea(c) >= MIN_CONTOUR_AREA
    ]

    if not valid_contours:
        return None, mask, None, None

    # Select largest green contour
    contour = max(
        valid_contours,
        key=cv2.contourArea
    )

    # Bounding box
    x, y, w, h = cv2.boundingRect(contour)

    # Draw contour
    cv2.drawContours(
        frame, [contour], -1, (0, 255, 0), 2
    )

    # Scan multiple horizontal levels
    scan_positions = np.linspace(
        y, y + h - 1, 7, dtype=int
    )

    lane_points = []

    for scan_y in scan_positions:

        row = mask[scan_y, x:x+w]

        green_pixels = np.where(row > 0)[0]

        if len(green_pixels) > 0:

            centre_x = x + int(
                np.median(green_pixels)
            )

            lane_points.append(
                (centre_x, scan_y)
            )

            cv2.circle(
                frame,
                (centre_x, scan_y),
                4,
                (255, 255, 0),
                -1
            )

    if not lane_points:
        return None, mask, None, None

    # Use middle scanline as lane centre
    lane_centre = lane_points[len(lane_points)//2][0]

    camera_centre = width // 2

    error = lane_centre - camera_centre

    # Draw camera centre
    cv2.circle(
        frame,
        (camera_centre, height // 2),
        7,
        (255, 0, 0),
        -1
    )

    # Draw lane centre
    cv2.circle(
        frame,
        (lane_centre, height // 2),
        7,
        (255, 255, 0),
        -1
    )

    # Estimate path heading from scanline points
    heading = 0.0

    if len(lane_points) >= 2:

        top_x = lane_points[0][0]
        bottom_x = lane_points[-1][0]

        heading = np.degrees(
            np.arctan2(
                top_x - bottom_x,
                scan_positions[-1] - scan_positions[0]
            )
        )

    return error, mask, lane_centre, heading


# ==========================================
# 5. MAIN LOOP
# ==========================================

try:

    while True:

        ret, frame = cap.read()

        if not ret:
            print("Camera frame error!")
            stop_motors()
            break

        height, width = frame.shape[:2]

        # ----------------------------------
        # GREEN LANE DETECTION
        # ----------------------------------

        error, mask, lane_centre, heading = detect_lane(frame)

        # ----------------------------------
        # ARUCO DETECTION
        # ----------------------------------

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        corners, ids, rejected = ARUCO_DETECTOR.detectMarkers(
            gray
        )

        detected_action = None

        if ids is not None:

            cv2.aruco.drawDetectedMarkers(
                frame, corners, ids
            )

            for marker_id in ids.flatten():

                action = MARKER_ACTIONS.get(
                    int(marker_id), "UNKNOWN"
                )

                detected_action = action

                cv2.putText(
                    frame,
                    f"ARUCO {marker_id}: {action}",
                    (20, 100),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 255),
                    2
                )

        # ----------------------------------
        # MOTOR CONTROL
        # ----------------------------------

        if detected_action == "STOP":

            stop_motors()

        elif detected_action == "SLOW DOWN":

            if error is not None:

                correction = KP * error

                correction = np.clip(
                    correction,
                    -MAX_TURN,
                    MAX_TURN
                )

                left_speed = 80 + correction
                right_speed = 80 - correction

                send_motors(left_speed, right_speed)

            else:
                stop_motors()

        elif error is not None:

            correction = KP * error

            correction = np.clip(
                correction,
                -MAX_TURN,
                MAX_TURN
            )

            left_speed = BASE_SPEED + correction
            right_speed = BASE_SPEED - correction

            send_motors(left_speed, right_speed)

        else:

            # No green lane detected
            stop_motors()

        # ----------------------------------
        # DISPLAY INFORMATION
        # ----------------------------------

        if error is not None:

            cv2.putText(
                frame,
                f"Lane Error: {error}",
                (20, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

            cv2.putText(
                frame,
                f"Heading: {heading:.2f}",
                (20, 65),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

        else:

            cv2.putText(
                frame,
                "LANE NOT DETECTED",
                (20, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2
            )

        cv2.imshow("AGV CAMERA VIEW", frame)
        cv2.imshow("GREEN LANE MASK", mask)

        # Quit
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

finally:

    stop_motors()

    cap.release()
    ser.close()

    cv2.destroyAllWindows()

    print("AGV STOPPED")
