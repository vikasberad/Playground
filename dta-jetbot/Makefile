PY=python3

.PHONY: edge host trt test fmt lint precommit install

edge:
	$(PY) -m edge.main

host:
	uvicorn host.api.server:app --host 0.0.0.0 --port 8000 --reload | cat

trt:
	$(PY) scripts/export_trt.py --model yolo --onnx models/yolo/yolov8n.onnx --engine-out models/yolo/yolov8n.engine --fp16
	$(PY) scripts/export_trt.py --model lanes --onnx models/lanes/lanes.onnx --engine-out models/lanes/lanes.engine --fp16

test:
	pytest -q | cat

fmt:
	black .
	isort .

lint:
	ruff check .

precommit:
	pre-commit install

install:
	$(PY) -m pip install -e .[edge,host,dev]

