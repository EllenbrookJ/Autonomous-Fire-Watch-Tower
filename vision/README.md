# Camera scripts

| Script | What it does | What it needs |
|---|---|---|
| `fire_detection.py` | Finds fire and smoke by color | One webcam or video file |
| `firetower_vision.py` | Finds hot spots, dry spots and waving hikers | A normal camera and a thermal camera |

## Setup

Use Python 3.12 or older. The newest MediaPipe removed a feature that `firetower_vision.py` depends on, so the version is fixed in `requirements.txt`.

```bash
pip install -r requirements.txt
```

## Run

```bash
python fire_detection.py                          # webcam
python fire_detection.py --source my_video.mp4    # video file
python firetower_vision.py                          # normal camera 0, thermal camera 1
```

`firetower_vision.py` uses made-up thermal calibration numbers. Replace them with the values for your own camera before you trust any temperature.
