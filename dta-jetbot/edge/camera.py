from __future__ import annotations

import os
from typing import Optional

import cv2


def get_gstreamer_pipeline(width: int = 1280, height: int = 720, fps: int = 30) -> str:
    return (
        f"nvarguscamerasrc ! video/x-raw(memory:NVMM), width=(int){width}, height=(int){height}, framerate=(fraction){fps}/1 "
        "! nvvidconv flip-method=0 ! video/x-raw, format=(string)BGRx ! videoconvert ! video/x-raw, format=(string)BGR ! appsink"
    )


class Camera:
    def __init__(self, pipeline: Optional[str] = None, width: int = 1280, height: int = 720, fps: int = 30) -> None:
        if pipeline:
            src = pipeline
        else:
            src = get_gstreamer_pipeline(width, height, fps)
        self.cap = cv2.VideoCapture(src)
        if not self.cap.isOpened():
            # Fallback to default camera index
            self.cap = cv2.VideoCapture(0)

    def read(self):
        ok, frame = self.cap.read()
        return ok, frame

    def release(self):
        if self.cap:
            self.cap.release()

