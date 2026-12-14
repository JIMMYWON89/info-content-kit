"""용도: 사진 한 장의 얼굴을 전부 블러(YuNet 검출, 타일+2배 확대로 작은 얼굴까지). 썸네일·가이드용 사진의 행인 얼굴 가리기.
출력 파일이 이미 있으면 멈춘다(덮어쓰기 금지).

사용 예:
  python blur_faces_still.py input.jpg output.jpg --model models/face/face_detection_yunet_2023mar.onnx
  python blur_faces_still.py input.jpg output.jpg --model ... --ymin 0.2   # 위쪽 20% 검출 무시(나무·조명 오검출 방지)
필요: opencv-python, numpy. 모델: OpenCV Zoo YuNet (MIT).
"""
import argparse
from pathlib import Path

import cv2
import numpy as np


def detect(img, det):
    H, W = img.shape[:2]
    boxes = []
    for scale, tile in ((1.0, 1600), (2.0, 800)):  # 원본 타일 + 2배 확대 타일
        for y0 in range(0, H, tile // 2):
            for x0 in range(0, W, tile // 2):
                t = img[y0:y0 + tile, x0:x0 + tile]
                if t.size == 0:
                    continue
                t2 = cv2.resize(t, None, fx=scale, fy=scale) if scale != 1 else t
                det.setInputSize((t2.shape[1], t2.shape[0]))
                _, f = det.detect(t2)
                for r in (f if f is not None else []):
                    x, y, w, h = r[:4] / scale
                    boxes.append((x0 + x, y0 + y, w, h))
    return boxes


def blur_boxes(img, boxes, ymin=0.0, pad=0.45):
    H, W = img.shape[:2]
    out = img.copy()
    n = 0
    for x, y, w, h in boxes:
        if y + h / 2 < H * ymin:
            continue
        x1, y1 = int(max(0, x - w * pad)), int(max(0, y - h * pad))
        x2, y2 = int(min(W, x + w * (1 + pad))), int(min(H, y + h * (1 + pad)))
        roi = out[y1:y2, x1:x2]
        if roi.size == 0:
            continue
        k = max(3, (max(x2 - x1, y2 - y1) // 3) | 1)
        small = cv2.resize(roi, (max(1, (x2 - x1) // 12), max(1, (y2 - y1) // 12)))  # 픽셀화: 복원 불가
        out[y1:y2, x1:x2] = cv2.GaussianBlur(cv2.resize(small, (x2 - x1, y2 - y1), interpolation=cv2.INTER_NEAREST), (k, k), 0)
        n += 1
    return out, n


def _selfcheck():
    img = np.random.default_rng(0).integers(0, 256, (100, 100, 3), dtype=np.uint8)
    orig = img.copy()
    out, n = blur_boxes(img, [(40, 40, 20, 20)])
    assert n == 1 and not np.array_equal(out[40:60, 40:60], orig[40:60, 40:60])  # 얼굴 영역 바뀜
    assert np.array_equal(out[:20], orig[:20]) and np.array_equal(img, orig)  # 바깥·원본 배열은 그대로
    _, n = blur_boxes(img, [(40, 0, 20, 10)], ymin=0.5)
    assert n == 0


if __name__ == "__main__":
    _selfcheck()
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--model", required=True, help="face_detection_yunet_2023mar.onnx")
    ap.add_argument("--ymin", type=float, default=0.0, help="ignore faces above this height ratio")
    a = ap.parse_args()
    if Path(a.dst).exists():
        raise SystemExit(f"{a.dst} 이미 있음: 덮어쓰지 않음")
    img = cv2.imdecode(np.fromfile(a.src, np.uint8), cv2.IMREAD_COLOR)  # 한글 경로 대응
    det = cv2.FaceDetectorYN.create(a.model, "", (320, 320), 0.45, 0.3, 5000)
    out, n = blur_boxes(img, detect(img, det), a.ymin)
    ext = Path(a.dst).suffix or ".jpg"
    cv2.imencode(ext, out, [cv2.IMWRITE_JPEG_QUALITY, 92] if ext.lower() in (".jpg", ".jpeg") else [])[1].tofile(a.dst)
    print(n, "faces blurred ->", a.dst)
