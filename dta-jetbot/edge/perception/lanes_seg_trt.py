from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import cv2
import numpy as np

from edge.utils.trt_loader import TRTModule


@dataclass
class LaneMetrics:
    mask: np.ndarray
    centerline: np.ndarray
    offset_cm: float
    heading_deg: float


def compute_centerline(binary_mask: np.ndarray) -> np.ndarray:
    h, w = binary_mask.shape
    ys = np.linspace(h * 0.5, h - 1, num=20).astype(np.int32)
    points = []
    for y in ys:
        col = binary_mask[y]
        xs = np.where(col > 0)[0]
        if len(xs) >= 2:
            # midpoint between leftmost and rightmost lane pixels
            x_mid = int((xs[0] + xs[-1]) / 2)
            points.append((x_mid, int(y)))
    if not points:
        return np.zeros((0, 2), dtype=np.int32)
    return np.array(points, dtype=np.int32)


def polyfit_heading(points: np.ndarray) -> float:
    if len(points) < 3:
        return 0.0
    # Fit line x = a*y + b, then heading relative to vertical
    ys = points[:, 1].astype(np.float32)
    xs = points[:, 0].astype(np.float32)
    A = np.vstack([ys, np.ones_like(ys)]).T
    a, b = np.linalg.lstsq(A, xs, rcond=None)[0]
    # heading angle from vertical: atan(dx/dy)
    angle_rad = np.arctan(a)
    angle_deg = float(np.degrees(angle_rad))
    return angle_deg


class LaneSegTRT:
    def __init__(self, engine_path: str, input_size: Tuple[int, int], cm_per_px: float = 0.2) -> None:
        self.trt = TRTModule(engine_path)
        self.input_size = input_size
        self.cm_per_px = cm_per_px
        self.dnn = None
        if not self.trt.available:
            onnx_path = engine_path.replace(".engine", ".onnx")
            try:
                self.dnn = cv2.dnn.readNetFromONNX(onnx_path)
            except Exception:
                self.dnn = None

    def infer(self, frame_bgr: np.ndarray) -> Optional[LaneMetrics]:
        h, w = frame_bgr.shape[:2]
        new_w, new_h = self.input_size
        resized = cv2.resize(frame_bgr, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        blob = resized.astype(np.float32) / 255.0
        blob = blob.transpose(2, 0, 1)[None]

        if self.trt.available:
            outputs = self.trt.infer([blob])
            if outputs is None:
                return None
            logits = outputs[0]
        elif self.dnn is not None:
            self.dnn.setInput(blob)
            logits = self.dnn.forward()
        else:
            return None

        # Assume output is [1,1,H,W] or [1,H,W]
        if logits.ndim == 4:
            probs = 1.0 / (1.0 + np.exp(-logits[0, 0]))
        elif logits.ndim == 3:
            probs = 1.0 / (1.0 + np.exp(-logits[0]))
        else:
            return None

        prob_resized = cv2.resize(probs, (w, h), interpolation=cv2.INTER_LINEAR)
        binary = (prob_resized > 0.5).astype(np.uint8) * 255
        centerline = compute_centerline(binary)

        if centerline.shape[0] == 0:
            return LaneMetrics(mask=binary, centerline=centerline, offset_cm=0.0, heading_deg=0.0)

        # Compute vehicle center at bottom of image
        x_vehicle = w // 2
        # take lowest point of centerline
        bottom_points = centerline[centerline[:, 1].argmax()]
        x_lane = int(bottom_points[0])
        offset_px = float(x_vehicle - x_lane)
        offset_cm = offset_px * self.cm_per_px
        heading_deg = polyfit_heading(centerline)
        return LaneMetrics(mask=binary, centerline=centerline, offset_cm=offset_cm, heading_deg=heading_deg)

