from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

import cv2
import numpy as np

from edge.utils.trt_loader import TRTModule


@dataclass
class Detection:
    xyxy: Tuple[float, float, float, float]
    cls: int
    conf: float
    label: str


def letterbox(image: np.ndarray, new_shape: Tuple[int, int]) -> Tuple[np.ndarray, float, Tuple[int, int]]:
    h, w = image.shape[:2]
    new_w, new_h = new_shape
    scale = min(new_w / w, new_h / h)
    resized = cv2.resize(image, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_LINEAR)
    pad_w = new_w - resized.shape[1]
    pad_h = new_h - resized.shape[0]
    top = pad_h // 2
    bottom = pad_h - top
    left = pad_w // 2
    right = pad_w - left
    boxed = cv2.copyMakeBorder(resized, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(114, 114, 114))
    return boxed, scale, (left, top)


def nms(boxes: np.ndarray, scores: np.ndarray, iou_thres: float) -> List[int]:
    idxs = cv2.dnn.NMSBoxes(
        bboxes=boxes.tolist(), scores=scores.tolist(), score_threshold=0.0, nms_threshold=iou_thres
    )
    if len(idxs) == 0:
        return []
    if isinstance(idxs, np.ndarray):
        idxs = idxs.flatten().tolist()
    elif isinstance(idxs, list) and len(idxs) > 0 and isinstance(idxs[0], (list, tuple, np.ndarray)):
        idxs = [i[0] for i in idxs]
    return idxs


class YOLOTRT:
    def __init__(
        self,
        engine_path: str,
        input_size: Tuple[int, int],
        conf_thres: float,
        iou_nms: float,
        classes_keep: Optional[List[str]] = None,
    ) -> None:
        self.trt = TRTModule(engine_path)
        self.input_size = input_size
        self.conf_thres = conf_thres
        self.iou_nms = iou_nms
        self.classes_keep = classes_keep
        self.labels = classes_keep or []

        # Fallback using OpenCV DNN if TRT is unavailable and ONNX exists
        self.dnn = None
        if not self.trt.available:
            onnx_path = engine_path.replace(".engine", ".onnx")
            if onnx_path and onnx_path.endswith(".onnx"):
                try:
                    self.dnn = cv2.dnn.readNetFromONNX(onnx_path)
                except Exception:
                    self.dnn = None

    def infer(self, frame_bgr: np.ndarray) -> List[Detection]:
        ih, iw = frame_bgr.shape[:2]
        new_w, new_h = self.input_size
        img, scale, pad = letterbox(frame_bgr, (new_w, new_h))
        blob = img.astype(np.float32) / 255.0
        blob = blob.transpose(2, 0, 1)[None]  # NCHW

        detections: List[Detection] = []

        if self.trt.available:
            outputs = self.trt.infer([blob])
            if outputs is None:
                return detections
            out = outputs[0]
        elif self.dnn is not None:
            self.dnn.setInput(blob)
            out = self.dnn.forward()
        else:
            return detections

        # Expecting output shape [1, num, 85] (xywh + obj + classes) for YOLOv8-like
        out = np.squeeze(out, axis=0)
        if out.ndim == 2 and out.shape[1] >= 6:
            boxes_xywh = out[:, :4]
            obj = out[:, 4]
            class_scores = out[:, 5:]
            class_ids = np.argmax(class_scores, axis=1)
            class_conf = class_scores[np.arange(len(class_ids)), class_ids]
            conf = obj * class_conf

            keep = conf >= self.conf_thres
            boxes_xywh = boxes_xywh[keep]
            conf = conf[keep]
            class_ids = class_ids[keep]

            # Convert to XYXY in original image coords
            boxes_xyxy = np.zeros_like(boxes_xywh)
            boxes_xyxy[:, 0] = boxes_xywh[:, 0] - boxes_xywh[:, 2] / 2  # x1
            boxes_xyxy[:, 1] = boxes_xywh[:, 1] - boxes_xywh[:, 3] / 2  # y1
            boxes_xyxy[:, 2] = boxes_xywh[:, 0] + boxes_xywh[:, 2] / 2  # x2
            boxes_xyxy[:, 3] = boxes_xywh[:, 1] + boxes_xywh[:, 3] / 2  # y2

            # Undo letterbox
            boxes_xyxy[:, [0, 2]] -= pad[0]
            boxes_xyxy[:, [1, 3]] -= pad[1]
            boxes_xyxy[:, [0, 2]] /= scale
            boxes_xyxy[:, [1, 3]] /= scale

            # NMS expects [x,y,w,h]
            boxes_for_nms = []
            for b in boxes_xyxy:
                x1, y1, x2, y2 = b
                boxes_for_nms.append([float(x1), float(y1), float(x2 - x1), float(y2 - y1)])
            idxs = nms(np.array(boxes_for_nms, dtype=np.float32), conf.astype(np.float32), self.iou_nms)

            for i in idxs:
                x1, y1, x2, y2 = boxes_xyxy[i]
                cid = int(class_ids[i])
                c = float(conf[i])
                label = str(cid)
                if self.labels and cid < len(self.labels):
                    label = self.labels[cid]
                detections.append(Detection((float(x1), float(y1), float(x2), float(y2)), cid, c, label))

        return detections

