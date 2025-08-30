from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


class TRTModule:
    """
    Lightweight TensorRT engine loader with a graceful fallback when TRT is unavailable.

    On Jetson with TensorRT available, loads the serialized engine and exposes `infer()`.
    When TensorRT is not available or engine is missing, acts as a stub that returns None.
    """

    def __init__(self, engine_path: str) -> None:
        self.engine_path = engine_path
        self._trt = None
        self._runtime = None
        self._engine = None
        self._context = None
        self._bindings: List[int] = []
        self._inputs: List[Dict[str, Any]] = []
        self._outputs: List[Dict[str, Any]] = []
        self._stream = None

        if not os.path.exists(engine_path):
            return

        try:
            import tensorrt as trt  # type: ignore
            import pycuda.driver as cuda  # type: ignore
            import pycuda.autoinit  # noqa: F401  # type: ignore

            self._trt = trt
            self._cuda = cuda

            logger = trt.Logger(trt.Logger.INFO)
            with open(engine_path, "rb") as f:
                engine_data = f.read()
            runtime = trt.Runtime(logger)
            engine = runtime.deserialize_cuda_engine(engine_data)
            context = engine.create_execution_context()

            self._runtime = runtime
            self._engine = engine
            self._context = context
            self._stream = cuda.Stream()

            for binding_idx in range(engine.num_bindings):
                name = engine.get_binding_name(binding_idx)
                dtype = trt.nptype(engine.get_binding_dtype(binding_idx))
                shape = list(context.get_binding_shape(binding_idx))
                if shape[0] == -1:
                    # default dynamic batch size 1
                    shape[0] = 1
                size = int(np.prod(shape))
                device_mem = cuda.mem_alloc(size * np.dtype(dtype).itemsize)
                self._bindings.append(int(device_mem))
                if engine.binding_is_input(binding_idx):
                    self._inputs.append({
                        "name": name, "shape": shape, "dtype": dtype, "device": device_mem
                    })
                else:
                    host_mem = np.empty(shape, dtype=dtype)
                    self._outputs.append({
                        "name": name, "shape": shape, "dtype": dtype, "device": device_mem, "host": host_mem
                    })
        except Exception:
            # Fallback if TRT/cuda not available
            self._trt = None

    @property
    def available(self) -> bool:
        return self._trt is not None and self._engine is not None and self._context is not None

    def infer(self, inputs: List[np.ndarray]) -> Optional[List[np.ndarray]]:
        if not self.available:
            return None
        assert len(inputs) == len(self._inputs), "Number of inputs must match engine bindings"
        trt = self._trt
        cuda = self._cuda
        assert trt is not None and cuda is not None

        # Set shapes for dynamic inputs
        for idx, host_in in enumerate(inputs):
            binding_idx = self._engine.get_binding_index(self._inputs[idx]["name"])  # type: ignore
            self._context.set_binding_shape(binding_idx, tuple(host_in.shape))

        # H2D
        for idx, host_in in enumerate(inputs):
            device_mem = self._inputs[idx]["device"]
            cuda.memcpy_htod_async(device_mem, host_in, self._stream)

        # Execute
        self._context.execute_async_v2(self._bindings, self._stream.handle)  # type: ignore

        # D2H
        outputs: List[np.ndarray] = []
        for out in self._outputs:
            host_mem = out["host"]
            cuda.memcpy_dtoh_async(host_mem, out["device"], self._stream)
            outputs.append(host_mem.copy())

        self._stream.synchronize()
        return outputs

