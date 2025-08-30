## Driving Teaching Assistant (DTA) for Jetson Nano JetBot

Production-grade monorepo for a Driving Teaching Assistant that runs on Jetson Nano (edge perception + scoring) and a laptop (host RAG+SLM + dashboard + reporting).

### Features
- Edge (Jetson Nano):
  - Camera ingestion (GStreamer/OpenCV)
  - YOLO (TRT-ready) object detection, lane metrics (offset, heading)
  - Event generation (lane departure, stop compliance stub)
  - On-screen HUD overlay and structured logging
  - Event streaming to host API
- Host (Laptop):
  - FastAPI endpoints for ingesting events and generating reports (stub HTML/PDF)
  - SQLite storage, simple dashboard scaffold (sessions + generate report)
  - RAG/SLM scaffolding for future rule-grounded narrative reports

### Repository Layout
See `configs/`, `edge/`, `host/`, `scripts/`, and `tests/` for details. Configurable via YAML.

### Quick Start
1) Clone and prepare Python environment (uv or poetry or pip):
```
python -m venv .venv
source .venv/bin/activate
pip install -e .[edge,host,dev]
pre-commit install
```

2) Configure environment:
```
cp .env.example .env
```
Edit `.env` with `HOST_API_URL`, camera pipeline, and paths.

3) Build TensorRT engines (on Jetson Nano) using trtexec:
```
make trt
```
Engines will be placed under `models/` paths defined in `configs/models.yaml`.

4) Run Host API + dashboard:
```
make host
```
Default at http://127.0.0.1:8000 (API) and dashboard scaffold in `host/dashboard/app.py`.

5) Run Edge (Jetson Nano):
```
make edge
```
This starts the camera loop, shows overlay, emits events, and streams to host.

### Environment Notes
- Jetson Nano (JetPack 4.x/5.x): Install OpenCV, TensorRT, and `trtexec` from NVIDIA JetPack SDK. Python dependencies via system pip or uv/poetry.
- Laptop Host (Ubuntu): Install Python 3.10+, `reportlab` for PDF, FastAPI/uvicorn.

### Models
- Place ONNX/TRT engines under `models/` as per `configs/models.yaml`.
- Use `scripts/export_trt.py` to convert ONNX to TensorRT (`trtexec` wrapper). For INT8 you can provide a calibration dataset; see `scripts/calibrate_int8.py`.

### Make Targets
- `make edge` — run `edge/main.py`
- `make host` — run `host/api/server.py` (FastAPI: ingest + report) and serve dashboard scaffold
- `make trt` — batch export ONNX→TRT for YOLO + lanes (editable in Makefile)
- `make test` — run unit + perf tests
- `make fmt` / `make lint` — code quality

### Configs
- `configs/models.yaml` — engine paths, input sizes, thresholds
- `configs/coach.yaml` — rubric and thresholds for events and scoring
- `configs/telemetry.yaml` — logging frequencies and destinations

### Status
This initial drop focuses on:
- Edge main loop with YOLO (TRT-ready, ONNX/OpenCV-DNN fallback), lane metrics, overlay, event emission (lane departure + stop compliance stub)
- Host API with `/ingest_event` and `/report` (stub), plus dashboard scaffold
- TRT export script wrapper using `trtexec`

Subsequent iterations will bring full INT8 calibration, sign classification integration, TTC calculation, and RAG+SLM reporting pipeline.

