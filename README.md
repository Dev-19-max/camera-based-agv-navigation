# Camera-Based AGV Navigation

A workshop prototype for an automated guided vehicle (AGV) using OpenCV to follow a green path and detect ArUco markers. The navigation script sends left and right motor commands to an Arduino over a serial connection.

## Demonstration

[Watch the AGV workshop demonstration](media/videos/agv-workshop-demo.mp4)

The workshop video shows the assembled AGV prototype. The setup photograph shows the vehicle, an Arduino and a Raspberry Pi connected on the work surface. The navigation code detects green lanes and reads 4x4 ArUco markers for stop and slow-down actions.

![AGV workshop setup](media/photos/agv-workshop-setup.jpeg)

![Still from the workshop video](media/photos/agv-demo-still.jpg)

![Camera and green-path detection output](media/photos/camera-detection.png)

## Project files

- `src/navigation.py` — camera processing and serial motor commands
- `tools/detect_aruco.py` — live marker detection test
- `tools/generate_markers.py` — generate marker images
- `tools/test_marker.py` — test detection on a saved marker
- `media/markers/` — printable DICT_4X4_50 markers, IDs 0–4
- `media/videos/` — workshop demonstration video

## Setup

Install Python and the dependencies with `python -m pip install -r requirements.txt`.

For the navigation script, connect the camera and Arduino. Update `SERIAL_PORT`, `BAUD_RATE` and `CAMERA_INDEX` in `src/navigation.py` for your setup. The current camera backend is Windows Media Foundation. The Arduino must accept newline-terminated left and right motor values in the format `left,right`.

Run `python src/navigation.py`. Press Q in the camera window to stop. Test with the wheels raised and keep a physical power cutoff available.

## Marker behavior

The script stops for marker 1 and reduces speed for marker 4. IDs 0, 2 and 3 are labeled START, TURN LEFT and TURN RIGHT in the display mapping. Dedicated start and turn maneuvers are not implemented in the current motor-control loop. The vehicle stops when the green lane is lost.

To test marker detection independently, run `python tools/test_marker.py` or `python tools/detect_aruco.py`.


## Training certificate

Certificate of completion for the Autonomous Navigation using AGVs and AMRs skill development programme, involving TiHAN, IIT Hyderabad.

![Training certificate](media/photos/tihan-certificate.png)

