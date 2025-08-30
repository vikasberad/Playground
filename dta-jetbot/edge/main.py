from __future__ import annotations

import os
import time
from pathlib import Path

import cv2

from edge.camera import Camera
from edge.io.edge_client import EdgeClient
from edge.io.logger import EdgeLogger
from edge.perception.detect_yolo_trt import YOLOTRT
from edge.perception.lanes_seg_trt import LaneSegTRT
from edge.scoring.events import StopComplianceState, make_event
from edge.ui.overlay import draw_overlay
from edge.utils.config import get_env, get_env_bool, load_configs
from edge.utils.timing import FPSMeter


def main():
    repo_root = str(Path(__file__).resolve().parents[1])
    cfg = load_configs(repo_root)

    host_url = get_env("HOST_API_URL", "http://127.0.0.1:8000")
    display_out = get_env_bool("DISPLAY_OUTPUT", True)

    # Prepare IO
    frames_dir = cfg.telemetry.get("log", {}).get("frames_dir", "logs/frames")
    sessions_dir = cfg.telemetry.get("log", {}).get("sessions_dir", "logs/sessions")
    os.makedirs(frames_dir, exist_ok=True)
    os.makedirs(sessions_dir, exist_ok=True)

    logger = EdgeLogger(frames_dir, sessions_dir)
    client = EdgeClient(host_url)

    # Load models
    yolo_cfg = cfg.models.get("yolo", {})
    yolo = YOLOTRT(
        engine_path=os.path.join(repo_root, yolo_cfg.get("engine_path", "models/yolo/yolov8n.engine")),
        input_size=tuple(yolo_cfg.get("img_size", [640, 384])),
        conf_thres=float(yolo_cfg.get("conf_thres", 0.4)),
        iou_nms=float(yolo_cfg.get("iou_nms", 0.45)),
        classes_keep=yolo_cfg.get("classes_keep", []),
    )

    lanes_cfg = cfg.models.get("lanes", {})
    lane = LaneSegTRT(
        engine_path=os.path.join(repo_root, lanes_cfg.get("engine_path", "models/lanes/lanes.engine")),
        input_size=tuple(lanes_cfg.get("img_size", [512, 288])),
        cm_per_px=float(lanes_cfg.get("postprocess", {}).get("homography_cm_per_px", 0.2)),
    )

    # Camera
    cam = Camera(pipeline=get_env("CAMERA_PIPELINE"))

    # Event/scoring state
    min_halt_s = float(cfg.coach.get("rules", {}).get("stop", {}).get("min_halt_s", 2.0))
    stop_state = StopComplianceState(min_halt_s=min_halt_s)
    session_id = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime())

    fps_yolo = FPSMeter(50)
    fps_lane = FPSMeter(50)
    fps_composite = FPSMeter(50)

    frame_idx = 0
    speed_mps = 0.0  # placeholder; could be estimated or read from motor driver

    win_name = "DTA Edge"
    if display_out:
        cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)

    try:
        while True:
            ok, frame = cam.read()
            if not ok or frame is None:
                time.sleep(0.01)
                continue

            # Inference
            fps_yolo.tick()
            dets = yolo.infer(frame)
            fps_lane.tick()
            lane_metrics = lane.infer(frame)

            lane_offset_cm = 0.0
            lane_heading_deg = 0.0
            centerline = None
            if lane_metrics is not None:
                lane_offset_cm = float(lane_metrics.offset_cm)
                lane_heading_deg = float(lane_metrics.heading_deg)
                centerline = lane_metrics.centerline

            # Events (stub for stop compliance using speed placeholder)
            stop_metrics = stop_state.update(speed_mps)
            if stop_metrics is not None:
                # Save frame as evidence
                frame_path = logger.save_frame(frame, frame_idx)
                ev = make_event(
                    session_id=session_id,
                    event_type="stop_compliance" if stop_metrics.get("halt_time_s", 0) >= min_halt_s else "rolling_stop",
                    metrics=stop_metrics,
                    perception={"lane_offset_cm": lane_offset_cm, "heading_deg": lane_heading_deg},
                    frame_path=frame_path,
                    rule_query="stopping requirement at stop line duration and position",
                    t=time.time(),
                )
                logger.save_event(ev)
                client.send_event(ev)

            # Overlay
            fps_composite.tick()
            fps_text = f"YOLO:{fps_yolo.fps:.1f} Lane:{fps_lane.fps:.1f} Compos:{fps_composite.fps:.1f}"
            vis = draw_overlay(frame.copy(), dets, centerline, lane_offset_cm, lane_heading_deg, fps_text)

            if display_out:
                cv2.imshow(win_name, vis)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

            frame_idx += 1
    finally:
        cam.release()
        if display_out:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

