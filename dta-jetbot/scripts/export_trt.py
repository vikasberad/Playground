from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys


def run_trtexec(onnx_path: str, engine_out: str, fp16: bool = False, int8: bool = False, calib_cache: str = "") -> int:
    cmd = [
        "trtexec",
        f"--onnx={onnx_path}",
        f"--saveEngine={engine_out}",
        "--workspace=2048",
    ]
    if fp16:
        cmd.append("--fp16")
    if int8:
        cmd.append("--int8")
        if calib_cache:
            cmd.append(f"--calib={calib_cache}")
    print("Running:", " ".join(shlex.quote(c) for c in cmd))
    return subprocess.call(cmd)


def main():
    p = argparse.ArgumentParser(description="Export ONNX to TensorRT engine using trtexec")
    p.add_argument("--model", required=True, choices=["yolo", "lanes", "signs", "depth"]) 
    p.add_argument("--onnx", required=True)
    p.add_argument("--engine-out", required=True)
    p.add_argument("--fp16", action="store_true")
    p.add_argument("--int8", action="store_true")
    p.add_argument("--calib-cache", default="")
    args = p.parse_args()

    os.makedirs(os.path.dirname(args.engine_out) or ".", exist_ok=True)
    rc = run_trtexec(args.onnx, args.engine_out, fp16=args.fp16, int8=args.int8, calib_cache=args.calib_cache)
    if rc != 0:
        print("trtexec failed with code", rc)
        sys.exit(rc)
    print("Saved engine:", args.engine_out)


if __name__ == "__main__":
    main()

