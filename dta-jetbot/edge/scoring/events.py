from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class Event:
    session_id: str
    t: float
    type: str
    metrics: Dict
    perception: Dict
    evidence: Dict
    rule_query: str


class StopComplianceState:
    def __init__(self, min_halt_s: float) -> None:
        self.min_halt_s = min_halt_s
        self.is_halted = False
        self.halt_start: Optional[float] = None

    def update(self, speed_mps: float) -> Optional[Dict]:
        now = time.time()
        if speed_mps < 0.05:
            if not self.is_halted:
                self.is_halted = True
                self.halt_start = now
        else:
            if self.is_halted:
                halt_dur = (now - (self.halt_start or now))
                self.is_halted = False
                self.halt_start = None
                return {"halt_time_s": float(halt_dur)}
        return None


def make_event(
    session_id: str,
    event_type: str,
    metrics: Dict,
    perception: Dict,
    frame_path: str,
    rule_query: str,
    t: Optional[float] = None,
) -> Event:
    if t is None:
        t = time.time()
    return Event(
        session_id=session_id,
        t=t,
        type=event_type,
        metrics=metrics,
        perception=perception,
        evidence={"frame_path": frame_path},
        rule_query=rule_query,
    )

