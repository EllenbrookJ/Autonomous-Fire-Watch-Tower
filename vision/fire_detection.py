"""
Drone vision fire detection for forest surveillance.
Detects fire and smoke in frames from a drone camera using HSV colour
segmentation and contour analysis.  Works with a live camera feed, a
pre-recorded video file, or individual images.
Dependencies:
    pip install opencv-python numpy
"""

import cv2
import numpy as np
from dataclasses import dataclass


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class Detection:
    """A single fire or smoke detection in one frame."""
    label: str          # "fire" or "smoke"
    confidence: float   # 0.0 – 1.0 (area-based heuristic)
    bbox: tuple         # (x, y, w, h) in pixels
    area_px: int        # contour area in pixels


# ---------------------------------------------------------------------------
# Colour masks
# ---------------------------------------------------------------------------

# Fire: bright reds, oranges, and yellows in HSV space.
# Two ranges are needed because red wraps around 0°/180° in OpenCV HSV.
FIRE_RANGES = [
    (np.array([0,   150,  80]),  np.array([15,  255, 255])),   # red-orange
    (np.array([165, 150,  80]),  np.array([180, 255, 255])),   # red wrap-around
    (np.array([16,  150,  80]),  np.array([35,  255, 255])),   # orange-yellow
]

# Smoke: desaturated greys/whites, moderately bright.
SMOKE_RANGES = [
    (np.array([0,  0,  120]), np.array([180, 50, 220])),
]


def _build_mask(hsv: np.ndarray, ranges: list) -> np.ndarray:
    mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
    for lo, hi in ranges:
        mask |= cv2.inRange(hsv, lo, hi)
    return mask


# ---------------------------------------------------------------------------
# Morphological cleanup
# ---------------------------------------------------------------------------

_FIRE_KERNEL  = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
_SMOKE_KERNEL = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))


def _clean_mask(mask: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    return mask


# ---------------------------------------------------------------------------
# Contour → Detection conversion
# ---------------------------------------------------------------------------

def _contours_to_detections(
    contours,
    label: str,
    frame_area: int,
    min_area: int,
    max_area_frac: float,
) -> list[Detection]:
    results = []
    for cnt in contours:
        area = int(cv2.contourArea(cnt))
        if area < min_area:
            continue
        if area > frame_area * max_area_frac:
            continue

        x, y, w, h = cv2.boundingRect(cnt)

        # Confidence: log-scaled fraction of the frame the detection fills.
        # Small blobs score lower; detections that fill ~5 % of the frame
        # saturate near 1.0.
        frac = area / frame_area
        confidence = float(np.clip(np.log1p(frac * 200) / np.log1p(10), 0.0, 1.0))

        results.append(Detection(label, round(confidence, 2), (x, y, w, h), area))

    return results


# ---------------------------------------------------------------------------
# Core detector
# ---------------------------------------------------------------------------

class FireDetector:
    """
    Detect fire and (optionally) smoke in BGR images.
    Parameters
    ----------
    min_fire_area:   minimum contour area (px²) to report as fire.
    min_smoke_area:  minimum contour area (px²) to report as smoke.
    detect_smoke:    whether to run the smoke detector at all.
    """

    def __init__(
        self,
        min_fire_area: int = 300,
        min_smoke_area: int = 1500,
        detect_smoke: bool = True,
    ):
        self.min_fire_area  = min_fire_area
        self.min_smoke_area = min_smoke_area
        self.detect_smoke   = detect_smoke

    def detect(self, frame: np.ndarray) -> list[Detection]:
        """
        Run detection on a single BGR frame.
        Returns a list of Detection objects (may be empty).
        """
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        frame_area = frame.shape[0] * frame.shape[1]
        detections = []

        # --- fire ---
        fire_mask = _clean_mask(_build_mask(hsv, FIRE_RANGES), _FIRE_KERNEL)
        contours, _ = cv2.findContours(fire_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        detections += _contours_to_detections(
            contours, "fire", frame_area,
            min_area=self.min_fire_area, max_area_frac=0.80,
        )

        # --- smoke ---
        if self.detect_smoke:
            # Exclude pixels already classified as fire to reduce false positives.
            smoke_mask = _clean_mask(_build_mask(hsv, SMOKE_RANGES), _SMOKE_KERNEL)
            smoke_mask = cv2.bitwise_and(smoke_mask, cv2.bitwise_not(fire_mask))
            s_contours, _ = cv2.findContours(smoke_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            detections += _contours_to_detections(
                s_contours, "smoke", frame_area,
                min_area=self.min_smoke_area, max_area_frac=0.90,
            )

        return detections


# ---------------------------------------------------------------------------
# Annotation helper
# ---------------------------------------------------------------------------

_COLOURS = {"fire": (0, 80, 255), "smoke": (160, 160, 160)}


def annotate_frame(frame: np.ndarray, detections: list[Detection]) -> np.ndarray:
    """Draw bounding boxes and labels onto a copy of *frame*."""
    out = frame.copy()
    for det in detections:
        x, y, w, h = det.bbox
        colour = _COLOURS.get(det.label, (0, 255, 0))
        cv2.rectangle(out, (x, y), (x + w, y + h), colour, 2)
        label = f"{det.label} {det.confidence:.0%}"
        cv2.putText(out, label, (x, max(y - 8, 12)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, colour, 2, cv2.LINE_AA)
    return out


# ---------------------------------------------------------------------------
# Live / video runner
# ---------------------------------------------------------------------------

def run(source: int | str = 0, show_window: bool = True) -> None:
    """
    Run the detector on a video source.
    Parameters
    ----------
    source:       0 for the default webcam, or a path to a video file.
    show_window:  display annotated frames in a GUI window.
    """
    detector = FireDetector()
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video source: {source!r}")

    print(f"Running fire detection on source: {source!r}  (press Q to quit)")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        detections = detector.detect(frame)

        if detections:
            labels = [f"{d.label}({d.confidence:.0%})" for d in detections]
            print(f"  ALERT: {', '.join(labels)}")

        if show_window:
            annotated = annotate_frame(frame, detections)
            cv2.imshow("Drone Fire Detection", annotated)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    cap.release()
    if show_window:
        cv2.destroyAllWindows()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Drone forest fire detector")
    parser.add_argument(
        "--source", default="0",
        help="Video source: 0 for webcam, or path to a video file (default: 0)",
    )
    parser.add_argument(
        "--no-window", action="store_true",
        help="Disable the GUI preview window (useful for headless drone systems)",
    )
    args = parser.parse_args()

    source = int(args.source) if args.source.isdigit() else args.source
    run(source=source, show_window=not args.no_window)
