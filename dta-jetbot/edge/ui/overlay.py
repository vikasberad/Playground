from __future__ import annotations

from typing import List, Tuple

import cv2

from edge.perception.detect_yolo_trt import Detection


def draw_overlay(
    frame_bgr,
    detections: List[Detection],
    lane_centerline,
    lane_offset_cm: float,
    heading_deg: float,
    fps_text: str = "",
):
    out = frame_bgr
    # Draw detections
    for det in detections:
        x1, y1, x2, y2 = map(int, det.xyxy)
        cv2.rectangle(out, (x1, y1), (x2, y2), (0, 255, 0), 2)
        label = f"{det.label}:{det.conf:.2f}"
        cv2.putText(out, label, (x1, max(0, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)

    # Draw lane centerline
    if lane_centerline is not None and len(lane_centerline) > 0:
        for i in range(len(lane_centerline) - 1):
            p1 = tuple(map(int, lane_centerline[i]))
            p2 = tuple(map(int, lane_centerline[i + 1]))
            cv2.line(out, p1, p2, (255, 0, 0), 2)

    # HUD text
    hud = f"offset_cm={lane_offset_cm:.1f} heading_deg={heading_deg:.1f} {fps_text}"
    cv2.putText(out, hud, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    return out

