
import cv2
from pathlib import Path

image_path = str(Path(__file__).resolve().parents[1] / "media" / "markers" / "marker_0.png")

image = cv2.imread(image_path)

if image is None:
    print("ERROR: Cannot find marker_0.png")
    exit()

aruco_dict = cv2.aruco.getPredefinedDictionary(
    cv2.aruco.DICT_4X4_50
)

parameters = cv2.aruco.DetectorParameters()
detector = cv2.aruco.ArucoDetector(aruco_dict, parameters)

corners, ids, rejected = detector.detectMarkers(image)

if ids is not None:
    print("SUCCESS! Detected IDs:", ids.flatten())
    cv2.aruco.drawDetectedMarkers(image, corners, ids)
else:
    print("FAILED: Generated marker was not recognised.")

cv2.imshow("Generated Marker Test", image)
cv2.waitKey(0)
cv2.destroyAllWindows()

