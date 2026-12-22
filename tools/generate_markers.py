
import cv2
import os
from pathlib import Path

# Use DICT_4X4_50
aruco_dict = cv2.aruco.getPredefinedDictionary(
    cv2.aruco.DICT_4X4_50
)

output_folder = str(Path(__file__).resolve().parents[1] / "media" / "markers")
os.makedirs(output_folder, exist_ok=True)

for marker_id in range(5):

    # Generate marker with a 1-bit border
    marker = cv2.aruco.generateImageMarker(
        aruco_dict,
        marker_id,
        600,
        borderBits=1
    )

    # Add a large white margin around marker
    final_image = cv2.copyMakeBorder(
        marker,
        100, 100, 100, 100,
        cv2.BORDER_CONSTANT,
        value=255
    )

    filename = os.path.join(
        output_folder,
        f"marker_{marker_id}.png"
    )

    cv2.imwrite(filename, final_image)

    print("Created:", filename)

print("All markers regenerated!")

