"""
FireTower Vision Prototype
- Fire detection from thermal (radiometric or calibrated) frames
- Dry-spot anomaly detection from thermal frames
- Lost hiker waving detection from RGB frames via MediaPipe Pose

Notes:
- Thermal cameras differ widely. Many provide 16-bit raw values that require the vendor SDK
  to convert to temperature (°C). This script supports either:
    (A) thermal frames already in °C as float32, OR
    (B) approximate linear calibration from 16-bit to °C (you must supply parameters).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

import cv2
import numpy as np

# ----------------------------
# Utility: bounding boxes
# ----------------------------
@dataclass
class BBox:
    x: int
    y: int
    w: int
    h: int
    score: float
    label: str

def _contours_to_bboxes(mask: np.ndarray, min_area_px: int, label: str, score: float) -> List[BBox]:
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out: List[BBox] = []
    for c in cnts:
        area = cv2.contourArea(c)
        if area < float(min_area_px):
            continue
        x, y, w, h = cv2.boundingRect(c)
        out.append(BBox(x=x, y=y, w=w, h=h, score=float(score), label=label))
    return out

# ----------------------------
# Thermal handling
# ----------------------------
@dataclass
class ThermalCalibration:
    """
    If your thermal feed is 16-bit raw values that roughly map to temperature,
    provide a linear mapping: temp_c = raw * scale + offset.

    IMPORTANT:
    - This is only a placeholder. Prefer vendor SDK radiometry for true temps.
    """
    scale: float = 0.04     # example placeholder
    offset: float = -273.15 # example placeholder

def default_raw_to_temp_c(raw16: np.ndarray, calib: ThermalCalibration) -> np.ndarray:
    if raw16.dtype != np.uint16:
        raise ValueError(f"Expected uint16 thermal frame; got {raw16.dtype}")
    temp_c = raw16.astype(np.float32) * calib.scale + calib.offset
    return temp_c

def ensure_temp_c(frame: np.ndarray,
                  raw_to_temp: Optional[Callable[[np.ndarray], np.ndarray]] = None) -> np.ndarray:
    """
    Accepts:
    - float32/float64 arrays that already represent temperature °C
    - uint16 raw frames convertible with raw_to_temp
    """
    if frame.dtype in (np.float32, np.float64):
        return frame.astype(np.float32)
    if frame.dtype == np.uint16:
        if raw_to_temp is None:
            raise ValueError("Thermal frame is uint16 but no raw_to_temp() converter was provided.")
        return raw_to_temp(frame).astype(np.float32)
    raise ValueError(f"Unsupported thermal dtype: {frame.dtype}")

# ----------------------------
# Fire detection (thermal)
# ----------------------------
@dataclass
class FireThermalConfig:
    # Typical thermal flame/hotspot thresholds vary by environment.
    # Start conservative and tune with real footage.
    fire_temp_c: float = 80.0          # absolute temperature threshold
    min_area_px: int = 120             # minimum connected area
    local_anomaly_sigma: float = 3.0   # local z-score threshold (optional)
    use_local_anomaly: bool = True

def detect_fire_thermal(temp_c: np.ndarray, cfg: FireThermalConfig) -> List[BBox]:
    """
    Simple hybrid detector:
    - absolute high-temp threshold, plus
    - optional local anomaly test (hot relative to neighborhood)
    """
    if temp_c.ndim != 2:
        raise ValueError("Thermal temp_c must be a 2D array (single channel).")

    abs_hot = (temp_c >= cfg.fire_temp_c).astype(np.uint8) * 255

    if cfg.use_local_anomaly:
        # Local baseline via Gaussian blur
        base = cv2.GaussianBlur(temp_c, (0, 0), sigmaX=7, sigmaY=7)
        resid = temp_c - base
        # Robust sigma estimate using MAD
        med = np.median(resid)
        mad = np.median(np.abs(resid - med)) + 1e-6
        sigma = 1.4826 * mad
        z = (resid - med) / (sigma + 1e-6)
        anomaly = (z >= cfg.local_anomaly_sigma).astype(np.uint8) * 255
        mask = cv2.bitwise_or(abs_hot, anomaly)
    else:
        mask = abs_hot

    # Clean mask
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_DILATE, kernel, iterations=2)

    # Score: use max temperature within each region (normalized)
    bboxes = _contours_to_bboxes(mask, cfg.min_area_px, label="fire_hotspot", score=1.0)
    # Refine scores by region max temp
    out: List[BBox] = []
    for bb in bboxes:
        region = temp_c[bb.y:bb.y+bb.h, bb.x:bb.x+bb.w]
        if region.size == 0:
            continue
        tmax = float(np.max(region))
        # map [fire_temp, fire_temp+80] to [0,1]
        score = np.clip((tmax - cfg.fire_temp_c) / 80.0, 0.0, 1.0)
        out.append(BBox(bb.x, bb.y, bb.w, bb.h, score=score, label=bb.label))
    return out

# ----------------------------
# Dry spot detection (thermal anomaly)
# ----------------------------
@dataclass
class DrySpotConfig:
    """
    Detects "dry/hot patches" as persistent warm anomalies vs local baseline.
    This is NOT a true moisture measurement. It is a thermal proxy.
    Tune for time-of-day; midday sun can create false positives.
    """
    anomaly_sigma: float = 2.5
    min_area_px: int = 300
    persistence_frames: int = 10
    max_gap_frames: int = 3

class DrySpotDetector:
    def __init__(self, cfg: DrySpotConfig):
        self.cfg = cfg
        self._accum = None
        self._last_hit = 0

    def update(self, temp_c: np.ndarray) -> List[BBox]:
        if temp_c.ndim != 2:
            raise ValueError("Thermal temp_c must be 2D.")

        base = cv2.GaussianBlur(temp_c, (0, 0), sigmaX=11, sigmaY=11)
        resid = temp_c - base

        med = np.median(resid)
        mad = np.median(np.abs(resid - med)) + 1e-6
        sigma = 1.4826 * mad
        z = (resid - med) / (sigma + 1e-6)

        hot = (z >= self.cfg.anomaly_sigma).astype(np.uint8)

        # Persistence accumulator
        if self._accum is None:
            self._accum = np.zeros_like(hot, dtype=np.int16)

        # decay a bit each frame
        self._accum = np.maximum(self._accum - 1, 0)
        # add hits
        self._accum += hot.astype(np.int16) * 3

        persistent = (self._accum >= int(self.cfg.persistence_frames)).astype(np.uint8) * 255

        kernel = np.ones((5, 5), np.uint8)
        persistent = cv2.morphologyEx(persistent, cv2.MORPH_OPEN, kernel, iterations=1)
        persistent = cv2.morphologyEx(persistent, cv2.MORPH_DILATE, kernel, iterations=1)

        bboxes = _contours_to_bboxes(persistent, self.cfg.min_area_px, label="dryspot_hot_anomaly", score=1.0)
        # Score based on mean z in region
        out: List[BBox] = []
        for bb in bboxes:
            region_z = z[bb.y:bb.y+bb.h, bb.x:bb.x+bb.w]
            if region_z.size == 0:
                continue
            zmean = float(np.mean(region_z))
            score = np.clip((zmean - self.cfg.anomaly_sigma) / 3.0, 0.0, 1.0)
            out.append(BBox(bb.x, bb.y, bb.w, bb.h, score=score, label=bb.label))
        return out

# ----------------------------
# Waving human detection (RGB + MediaPipe Pose)
# ----------------------------
@dataclass
class WavingConfig:
    """
    Heuristic:
    - Person is waving if wrist is above shoulder AND
    - wrist horizontal position oscillates (sign changes in velocity) over recent frames
    """
    min_visibility: float = 0.6
    history_len: int = 20
    min_oscillations: int = 4
    wrist_above_shoulder_margin: float = 0.03  # normalized image coords

class WavingDetector:
    def __init__(self, cfg: WavingConfig):
        self.cfg = cfg
        self._hist_left: List[float] = []
        self._hist_right: List[float] = []

        import mediapipe as mp
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            enable_segmentation=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )

    def _push(self, arr: List[float], v: float):
        arr.append(v)
        if len(arr) > self.cfg.history_len:
            arr.pop(0)

    def _oscillation_count(self, xs: List[float]) -> int:
        if len(xs) < 6:
            return 0
        v = np.diff(np.array(xs, dtype=np.float32))
        # count sign changes in velocity
        signs = np.sign(v)
        # ignore zeros by forward-fill
        for i in range(1, len(signs)):
            if signs[i] == 0:
                signs[i] = signs[i-1]
        changes = np.sum(signs[1:] * signs[:-1] < 0)
        return int(changes)

    def update(self, bgr: np.ndarray) -> Dict[str, bool]:
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        res = self.pose.process(rgb)
        out = {"left_wave": False, "right_wave": False}

        if not res.pose_landmarks:
            self._hist_left.clear()
            self._hist_right.clear()
            return out

        lm = res.pose_landmarks.landmark

        # indices from MediaPipe Pose
        LEFT_WRIST, RIGHT_WRIST = 15, 16
        LEFT_SHOULDER, RIGHT_SHOULDER = 11, 12

        lw, rw = lm[LEFT_WRIST], lm[RIGHT_WRIST]
        ls, rs = lm[LEFT_SHOULDER], lm[RIGHT_SHOULDER]

        # visibility check
        if lw.visibility >= self.cfg.min_visibility and ls.visibility >= self.cfg.min_visibility:
            self._push(self._hist_left, float(lw.x))
            left_above = (lw.y + self.cfg.wrist_above_shoulder_margin) < ls.y
            left_osc = self._oscillation_count(self._hist_left)
            out["left_wave"] = bool(left_above and left_osc >= self.cfg.min_oscillations)

        if rw.visibility >= self.cfg.min_visibility and rs.visibility >= self.cfg.min_visibility:
            self._push(self._hist_right, float(rw.x))
            right_above = (rw.y + self.cfg.wrist_above_shoulder_margin) < rs.y
            right_osc = self._oscillation_count(self._hist_right)
            out["right_wave"] = bool(right_above and right_osc >= self.cfg.min_oscillations)

        return out

# ----------------------------
# Visualization helpers
# ----------------------------
def draw_bboxes(img: np.ndarray, boxes: List[BBox]) -> np.ndarray:
    out = img.copy()
    for bb in boxes:
        cv2.rectangle(out, (bb.x, bb.y), (bb.x + bb.w, bb.y + bb.h), (0, 255, 0), 2)
        text = f"{bb.label}:{bb.score:.2f}"
        cv2.putText(out, text, (bb.x, max(0, bb.y - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    return out

def thermal_to_colormap(temp_c: np.ndarray, vmin: float = 0.0, vmax: float = 120.0) -> np.ndarray:
    # Normalize and colorize for display only
    norm = np.clip((temp_c - vmin) / (vmax - vmin + 1e-6), 0.0, 1.0)
    img8 = (norm * 255).astype(np.uint8)
    return cv2.applyColorMap(img8, cv2.COLORMAP_INFERNO)

# ----------------------------
# Main loop (demo)
# ----------------------------
def main(
    rgb_source: int | str = 0,
    thermal_source: int | str = 1,
):
    # RGB capture
    cap_rgb = cv2.VideoCapture(rgb_source)
    if not cap_rgb.isOpened():
        raise RuntimeError(f"Could not open RGB source: {rgb_source}")

    # Thermal capture:
    # - If your thermal is a video file with 8-bit display (not radiometric), this won't give true temps.
    # - For real use, ingest radiometric frames and convert to °C.
    cap_th = cv2.VideoCapture(thermal_source)
    if not cap_th.isOpened():
        raise RuntimeError(f"Could not open thermal source: {thermal_source}")

    # For uint16 thermal streams, you'd need a proper capture method; OpenCV often decodes to 8-bit.
    # This demo assumes:
    # - thermal feed is already approximate temps encoded as 8-bit or 16-bit (environment-specific).
    calib = ThermalCalibration(scale=0.5, offset=0.0)  # placeholder; replace for your sensor

    def raw_to_temp(frame_any: np.ndarray) -> np.ndarray:
        # If OpenCV gives 8-bit grayscale, treat it as "pseudo temp" for demo.
        if frame_any.dtype == np.uint8:
            return frame_any.astype(np.float32)
        if frame_any.dtype == np.uint16:
            return default_raw_to_temp_c(frame_any, calib)
        if frame_any.dtype in (np.float32, np.float64):
            return frame_any.astype(np.float32)
        # fallback: convert
        return frame_any.astype(np.float32)

    fire_cfg = FireThermalConfig(fire_temp_c=80.0, min_area_px=120, local_anomaly_sigma=3.0, use_local_anomaly=True)
    dry_cfg = DrySpotConfig(anomaly_sigma=2.5, min_area_px=300, persistence_frames=10)

    dry_detector = DrySpotDetector(dry_cfg)
    waving = WavingDetector(WavingConfig())

    print("Press 'q' to quit.")
    while True:
        ok_rgb, frame_rgb = cap_rgb.read()
        ok_th, frame_th = cap_th.read()
        if not ok_rgb or not ok_th:
            break

        # Thermal preprocessing: ensure single channel
        if frame_th.ndim == 3:
            # if thermal arrives as BGR visualization, convert to gray pseudo-frame
            th_gray = cv2.cvtColor(frame_th, cv2.COLOR_BGR2GRAY)
        else:
            th_gray = frame_th

        temp_c = ensure_temp_c(th_gray, raw_to_temp=raw_to_temp)

        fires = detect_fire_thermal(temp_c, fire_cfg)
        dryspots = dry_detector.update(temp_c)
        wave = waving.update(frame_rgb)

        # Compose display
        th_vis = thermal_to_colormap(temp_c, vmin=float(np.percentile(temp_c, 5)), vmax=float(np.percentile(temp_c, 99)))
        th_vis = draw_bboxes(th_vis, fires + dryspots)

        rgb_vis = frame_rgb.copy()

        # Put wave status
        status = f"WAVE(L={wave['left_wave']}, R={wave['right_wave']})"
        cv2.putText(rgb_vis, status, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

        # Basic alert prints (replace with ROS topics / event messages)
        if any(bb.score >= 0.5 for bb in fires):
            print(f"[ALERT] Fire hotspot detected at {time.time():.0f} with {len(fires)} region(s).")

        if any(bb.score >= 0.5 for bb in dryspots):
            print(f"[INFO] Persistent hot/dry anomaly detected at {time.time():.0f} with {len(dryspots)} region(s).")

        if wave["left_wave"] or wave["right_wave"]:
            print(f"[ALERT] Possible distress wave detected at {time.time():.0f}.")

        cv2.imshow("RGB", rgb_vis)
        cv2.imshow("Thermal", th_vis)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap_rgb.release()
    cap_th.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    # Examples:
    # main(rgb_source=0, thermal_source=1)
    # main(rgb_source="rgb.mp4", thermal_source="thermal.mp4")
    main(rgb_source=0, thermal_source=1)
