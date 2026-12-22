
import cv2

print("Starting AGV ArUco detector...")

# Open DroidCam using the working camera configuration
cap = cv2.VideoCapture(0, cv2.CAP_MSMF)

if not cap.isOpened():
    print("ERROR: Could not open camera 0")
    exit()

print("Camera connected successfully!")

# Same dictionary used to generate your markers
aruco_dict = cv2.aruco.getPredefinedDictionary(
    cv2.aruco.DICT_4X4_50
)

parameters = cv2.aruco.DetectorParameters()
detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)

while True:

    ret, frame = cap.read()

    if not ret:
        print("ERROR: Cannot read camera frame")
        break

    # Detect ArUco markers
    corners, ids, rejected = detector.detectMarkers(frame)

    if ids is not None:

        cv2.aruco.drawDetectedMarkers(frame, corners, ids)

        for i, marker_id in enumerate(ids.flatten()):
            print("DETECTED ARUCO ID:", marker_id)

            cv2.putText(
                frame,
                f"ARUCO ID: {marker_id}",
                (20, 50 + i * 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                3
            )

    else:
        cv2.putText(
            frame,
            "NO ARUCO MARKER",
            (20, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255),
            3
        )

    cv2.imshow("AGV CAMERA - ARUCO TEST", frame)

    key = cv2.waitKey(1) & 0xFF

    if key == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
