from __future__ import annotations

import os
from dataclasses import asdict
from typing import Optional

import httpx

from edge.scoring.events import Event


class EdgeClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.client = httpx.Client(timeout=5.0)

    def send_event(self, event: Event) -> Optional[int]:
        try:
            resp = self.client.post(f"{self.base_url}/ingest_event", json=asdict(event))
            return resp.status_code
        except Exception:
            return None

