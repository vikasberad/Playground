import time
from collections import deque


class FPSMeter:
    def __init__(self, window: int = 50) -> None:
        self.window = window
        self.times = deque(maxlen=window)
        self.last = None

    def tick(self) -> float:
        now = time.time()
        if self.last is not None:
            dt = now - self.last
            self.times.append(dt)
        self.last = now
        return self.fps

    @property
    def fps(self) -> float:
        if not self.times:
            return 0.0
        avg = sum(self.times) / len(self.times)
        if avg <= 1e-9:
            return 0.0
        return 1.0 / avg

