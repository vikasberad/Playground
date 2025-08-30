from __future__ import annotations

import os
import time
from dataclasses import asdict
from typing import Dict

import cv2

from edge.scoring.events import Event


class EdgeLogger:
    def __init__(self, frames_dir: str, sessions_dir: str) -> None:
        self.frames_dir = frames_dir
        self.sessions_dir = sessions_dir
        os.makedirs(self.frames_dir, exist_ok=True)
        os.makedirs(self.sessions_dir, exist_ok=True)

    def save_frame(self, frame_bgr, frame_idx: int) -> str:
        path = os.path.join(self.frames_dir, f"{frame_idx:06d}.jpg")
        cv2.imwrite(path, frame_bgr)
        return path

    def save_event(self, event: Event) -> str:
        sess_dir = os.path.join(self.sessions_dir, event.session_id)
        os.makedirs(sess_dir, exist_ok=True)
        fname = os.path.join(sess_dir, f"{int(time.time()*1000)}_{event.type}.json")
        try:
            import json

            with open(fname, "w", encoding="utf-8") as f:
                json.dump(asdict(event), f)
        except Exception:
            pass
        return fname

