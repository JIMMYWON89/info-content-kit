"""용도: 영상 속 얼굴을 블러(모자이크+가우시안, 복원 불가). 기준 인물(--ref-dir 의 본인 촬영 영상 속 얼굴)만 남기고 나머지는 블러.
--ref-dir 를 안 주면 모든 얼굴을 블러한다. 결과: <입력>_blur.mp4 (오디오 그대로 복사), <입력>_blur.faces.json, .boxes.json
원본은 덮어쓰지 않는다.

사용 예:
  python face_blur.py reel.mp4 --models-dir models/face                       # 모든 얼굴 블러
  python face_blur.py reel.mp4 --models-dir models/face --ref-dir refs/selfie  # 기준 인물 얼굴만 유지
  python face_blur.py reel.mp4 --models-dir models/face --ref-dir refs/selfie --hints hints.json
    hints.json = {"user_face_hints":[{"start":3,"end":5,"x":0.6,"y":0.4}], "cuts":[1.75,3.0], "no_blur_ranges":[[10,12]]}

모델(직접 내려받아 --models-dir 에 둔다, OpenCV Zoo):
  face_detection_yunet_2023mar.onnx (MIT)    https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet
  face_recognition_sface_2021dec.onnx (Apache-2.0) https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface
필요: ffmpeg/ffprobe, opencv-python, numpy. 인코더: hevc_nvenc(NVIDIA) 가능하면 사용, 아니면 libx265.
얼굴 인식은 완벽하지 않다. 결과 프레임을 사람이 직접 확인할 것.
"""
import json, subprocess, sys
from pathlib import Path

import cv2
import numpy as np

MODELS = Path("models/face")  # --models-dir
REF_DIR = None                # --ref-dir (없으면 모든 얼굴 블러)
VIDEO_EXT = {".mov", ".mp4", ".m4v", ".mkv", ".webm"}
FFMPEG = "ffmpeg"
DW = 1080                 # detection width
USER_SIM = 0.30           # cosine to the reference person's mean face (measured on one test set: person 0.37-0.87, others <= 0.23)
DET_SCORE = 0.45          # low on purpose: a false blur is cheaper than a missed face
TILE, TILE_O, TILE_S = 720, 120, 1.5  # full-res tiles, overlap, upscale: back-row faces are ~15-30 px at 1080 wide
TILE_SCORE = 0.65         # below this tile hits were bags, hats, floor, tent, a radio logo, eye pairs (checked by eye)
BIG_SCORE = 0.75         # faces wider than 150 px (at 1080 wide) are detected confidently when real
MIN_FRAMES = 3            # a face must be seen in >= 3 frames of its track to be blurred
HOLD = 4                  # frames a blur box stays before/after its track
GROW_W, GROW_H = 1.5, 1.7


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:stream_side_data=rotation", "-of", "json", str(path)],
                         capture_output=True, text=True).stdout
    s = json.loads(out)["streams"][0]
    num, den = map(int, s["r_frame_rate"].split("/"))
    rot = max([abs(int(d.get("rotation", 0))) for d in s.get("side_data_list", [])] + [0])
    w, h = (s["height"], s["width"]) if rot in (90, 270) else (s["width"], s["height"])  # ffmpeg auto-rotates phone clips
    return w, h, num / den


def frames(path, w, h):
    p = subprocess.Popen([FFMPEG, "-v", "error", "-i", str(path), "-vf", f"scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=w * h * 3 * 2)
    while True:
        buf = p.stdout.read(w * h * 3)
        if len(buf) < w * h * 3:
            break
        yield np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy()
    p.wait()


def frames_yuv(path, w, h):
    """Native 10-bit planes, no colour conversion: pixels outside the blur stay as decoded."""
    n = w * h * 3 // 2
    p = subprocess.Popen([FFMPEG, "-v", "error", "-i", str(path), "-fps_mode", "passthrough", "-f", "rawvideo",
                          "-pix_fmt", "yuv420p10le", "-"], stdout=subprocess.PIPE, bufsize=n * 4)
    while True:
        buf = p.stdout.read(n * 2)
        if len(buf) < n * 2:
            break
        a = np.frombuffer(buf, np.uint16).copy()
        yield a[:w * h].reshape(h, w), a[w * h:w * h * 5 // 4].reshape(h // 2, w // 2), a[w * h * 5 // 4:].reshape(h // 2, w // 2), a
    p.wait()


class Faces:
    def __init__(self):
        self.det = cv2.FaceDetectorYN.create(str(MODELS / "face_detection_yunet_2023mar.onnx"), "", (320, 320),
                                             DET_SCORE, 0.3, 5000)
        self.rec = cv2.FaceRecognizerSF.create(str(MODELS / "face_recognition_sface_2021dec.onnx"), "")

    def detect(self, img):
        h, w = img.shape[:2]
        self.det.setInputSize((w, h))
        found = self.det.detect(img)[1]
        # big boxes need a confident score: the 0.45-0.6 big hits were hands, a sweater, a street
        return [] if found is None else [d for d in found if d[14] >= (BIG_SCORE if d[2] > 150 else DET_SCORE)
                                         and d[2] >= 8 and 0.9 <= d[3] / d[2] <= 1.9]  # faces are a bit taller than wide

    def detect_all(self, img, full):
        """Whole DW frame + overlapping tiles of the full-res frame (upscaled TILE_S) for small crowd faces.
        Returns DW coords. Tile hits only count when small and not already covered by a whole-frame hit
        (on big faces they fired on eyes/glasses/caption text)."""
        whole = [d for d in self.detect(img) if not texty(img, d)]
        k = img.shape[1] / full.shape[1]  # full-res -> DW
        tiles = []
        h, w = full.shape[:2]
        for y0 in range(0, max(1, h - TILE_O), TILE - TILE_O):
            for x0 in range(0, max(1, w - TILE_O), TILE - TILE_O):
                for d in self.detect(cv2.resize(full[y0:y0 + TILE, x0:x0 + TILE], None, fx=TILE_S, fy=TILE_S)):
                    d = d.copy()
                    d[:14] /= TILE_S
                    d[[0, 4, 6, 8, 10, 12]] += x0  # x of box + 5 landmarks (index 2/3 are w/h)
                    d[[1, 5, 7, 9, 11, 13]] += y0
                    d[:14] *= k
                    if d[2] < 70 and d[14] >= TILE_SCORE and not texty(img, d) and \
                            all(iou(tuple(d[:4]), tuple(q[:4])) < 0.05 for q in whole):
                        tiles.append(d)
        return nms(whole + tiles)

    def feature(self, img, d):
        return self.rec.feature(self.rec.alignCrop(img, d)).flatten()


def nms(dets):
    if not dets:
        return []
    keep = cv2.dnn.NMSBoxes([list(map(int, d[:4])) for d in dets], [float(d[14]) for d in dets], 0.0, 0.3)
    return [dets[i] for i in np.array(keep).flatten()]


def texty(img, d):
    """Mostly pure-white pixels = caption text/box, not a face."""
    x, y, w, h = (int(v) for v in d[:4])
    roi = img[max(0, y):y + h, max(0, x):x + w]
    return roi.size > 0 and (roi.min(axis=2) > 230).mean() > 0.3


def sim(a, centre):
    """Cosine to the mean of the user's reference faces (max over all refs let crowd faces score 0.5)."""
    return float(centre @ (a / np.linalg.norm(a)))


def reference(faces):
    refs = []
    for mov in sorted(p for p in Path(REF_DIR).iterdir() if p.suffix.lower() in VIDEO_EXT):
        w, h, _ = probe(mov)
        h2 = round(h * DW / w / 2) * 2
        for i, img in enumerate(frames(mov, DW, h2)):
            if i % 10:
                continue
            ds = faces.detect(img)
            if ds:
                d = max(ds, key=lambda d: d[2] * d[3])
                f = faces.feature(img, d)
                refs.append(f / np.linalg.norm(f))
    assert len(refs) >= 20, f"only {len(refs)} reference faces in {REF_DIR}"
    c = np.mean(refs, axis=0)
    return c / np.linalg.norm(c), len(refs)


def iou(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    return inter / (a[2] * a[3] + b[2] * b[3] - inter + 1e-9)


def track(per_frame, max_gap=6):
    """per_frame[i] = [(box, sim)] -> tracks [{frames: {i: (box, sim)}}] by greedy IoU with a short memory."""
    tracks, live = [], []
    for i, faces in enumerate(per_frame):
        used = set()
        for box, s in sorted(faces, key=lambda f: -f[0][2] * f[0][3]):
            best = max((t for t in live if id(t) not in used and i - t["last"] <= max_gap),
                       key=lambda t: iou(t["box"], box), default=None)
            if best is None or iou(best["box"], box) < 0.2:
                best = {"frames": {}}
                tracks.append(best)
                live.append(best)
            best["frames"][i] = (box, s)
            best["box"], best["last"] = box, i
            used.add(id(best))
        live = [t for t in live if i - t["last"] <= max_gap]
    return tracks


def is_user(t):
    return t.get("user", False)


def mark_users(tracks, link=30, cuts=()):
    """Seeds: tracks whose faces mostly match the user (>= USER_SIM; long enough or very sure) or hinted ones.
    Then each seed may extend once, to the single nearest track that starts (ends) at the same spot within `link`
    frames after (before) it, never across a cut. Not transitive: chaining spread 'user' through a whole crowd."""
    for t in tracks:
        sims = [s for _, s in t["frames"].values() if s is not None]
        t["user"] = t.get("user", False) or (bool(sims) and sum(s >= USER_SIM for s in sims) >= 0.5 * len(sims)
                                             and (len(t["frames"]) >= 5 or max(sims) >= 0.5))
    seeds = [u for u in tracks if u["user"]]
    same_shot = lambda i, j: not any(min(i, j) < c <= max(i, j) for c in cuts)
    for u in seeds:
        ua, ub = min(u["frames"]), max(u["frames"])
        after = [t for t in tracks if not t["user"] and 0 < min(t["frames"]) - ub <= link and same_shot(ub, min(t["frames"]))
                 and near(u["frames"][ub][0], t["frames"][min(t["frames"])][0])]
        before = [t for t in tracks if not t["user"] and 0 < ua - max(t["frames"]) <= link and same_shot(max(t["frames"]), ua)
                  and near(u["frames"][ua][0], t["frames"][max(t["frames"])][0])]
        for cand, edge, own in ((after, min, ub), (before, max, ua)):
            if cand:
                dist = lambda t: np.hypot(*(np.array(t["frames"][edge(t["frames"])][0][:2]) - u["frames"][own][0][:2]))
                min(cand, key=dist)["user"] = True
    return tracks


def apply_hints(tracks, hints, fps, W, H):
    """Manual 'the user is here' points for shots the model can't decide (side view, ~50 px face).
    hint = {start, end, x, y} in seconds and 0-1 frame coords (W, H = detection frame size)."""
    for h in hints:
        a, b = h["start"] * fps, h["end"] * fps
        for t in tracks:
            inside = [box for i, (box, _) in t["frames"].items() if a <= i < b]
            if len(inside) >= 0.5 * len(t["frames"]):
                cx = np.mean([x + w / 2 for x, y, w, hh in inside]) / W
                cy = np.mean([y + hh / 2 for x, y, w, hh in inside]) / H
                if abs(cx - h["x"]) < 0.06 and abs(cy - h["y"]) < 0.04:
                    t["user"] = True
    return tracks


def near(p, q):
    """Same spot: centres closer than half the bigger face width."""
    d = np.hypot(p[0] + p[2] / 2 - q[0] - q[2] / 2, p[1] + p[3] / 2 - q[1] - q[3] / 2)
    return d < 1.0 * max(p[2], q[2])  # 0.5 missed the user after a 17-frame head-down gap in a zooming shot


def blur_boxes(tracks, n):
    """frame -> list of enlarged boxes to blur; gaps inside a track are interpolated, ends held HOLD frames."""
    out = [[] for _ in range(n)]
    for t in tracks:
        if is_user(t) or len(t["frames"]) < MIN_FRAMES:  # one-off hits are noise (hands, patterns, text)
            continue
        ks = sorted(t["frames"])
        for a, b in zip(ks, ks[1:] + [None]):
            box = np.array(t["frames"][a][0], float)
            stop = b if b is not None and b - a <= 8 else a + 1
            nxt = np.array(t["frames"][b][0], float) if b is not None else box
            for i in range(a, stop):
                r = (i - a) / max(1, stop - a) if stop == b else 0
                out[i].append(box * (1 - r) + nxt * r)
        for i in list(range(ks[0] - HOLD, ks[0])) + list(range(ks[-1] + 1, ks[-1] + 1 + HOLD)):
            if 0 <= i < n:
                out[i].append(np.array(t["frames"][ks[0] if i < ks[0] else ks[-1]][0], float))
    return out


def grow(box, scale, W, H):
    x, y, w, h = box * scale
    cx, cy = x + w / 2, y + h / 2 - 0.1 * h  # a bit upward: hair/forehead
    w, h = w * GROW_W, h * GROW_H
    return int(max(0, cx - w / 2)), int(max(0, cy - h / 2)), int(min(W, cx + w / 2)), int(min(H, cy + h / 2))


def blur(plane, x0, y0, x1, y1):
    roi = plane[y0:y1, x0:x1]
    if roi.size == 0:
        return
    h, w = roi.shape[:2]
    small = cv2.resize(roi, (max(1, w // 12), max(1, h // 12)), interpolation=cv2.INTER_AREA)  # pixelate: not invertible
    k = max(3, (min(w, h) // 4) | 1)
    roi[:] = cv2.GaussianBlur(cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR), (k, k), 0)


def caption_mask(y, u, v):
    """Caption text/box pixels (near-white, colourless) plus a 5 px margin for the outline: never blurred."""
    white = (y > 860) & (np.abs(cv2.resize(u, y.shape[::-1]).astype(int) - 512) < 40) &             (np.abs(cv2.resize(v, y.shape[::-1]).astype(int) - 512) < 40)
    return cv2.dilate(white.astype(np.uint8), np.ones((11, 11), np.uint8)) > 0


def main(src, hints=(), cuts=(), skip=()):
    """skip = [[start, end], ...] seconds with nothing to blur (checked by eye): no detection there."""
    src = Path(src).resolve()
    out = src.with_name(src.stem + "_blur.mp4")
    assert out != src
    W, H, fps = probe(src)
    dh = round(H * DW / W / 2) * 2
    faces = Faces()
    refs, n_refs = reference(faces) if REF_DIR else (None, 0)
    print(f"reference faces: {n_refs}" if REF_DIR else "no --ref-dir: every face is blurred")

    per_frame = []
    for i, full in enumerate(frames(src, W, H)):
        row = []
        if any(a <= i / fps < b for a, b in skip):
            per_frame.append(row)
            continue
        img = cv2.resize(full, (DW, dh), interpolation=cv2.INTER_AREA)
        for d in faces.detect_all(img, full):
            # embeddings are only trustworthy on faces big enough to align
            s = sim(faces.feature(img, d), refs) if refs is not None and min(d[2], d[3]) >= 40 else None
            row.append((tuple(float(v) for v in d[:4]), s))
        per_frame.append(row)
        if i % 100 == 0:
            print(f"pass1 frame {i}: {len(row)} faces", flush=True)
    n = len(per_frame)
    cut_frames = [round(c * fps) for c in cuts]
    tracks = mark_users(apply_hints(track(per_frame), hints, fps, DW, dh), cuts=cut_frames)
    boxes = blur_boxes(tracks, n)
    boxes = [[] if any(a <= i / fps < b for a, b in skip) else bx for i, bx in enumerate(boxes)]  # HOLD spill
    user_frames = sorted({i for t in tracks if is_user(t) for i in t["frames"]})
    user_boxes = [[np.array(b, float) for t in tracks if is_user(t) for k, (b, _) in t["frames"].items() if k == i]
                  for i in range(n)]

    ranges, start = [], None
    for i in range(n + 1):
        on = i in set(user_frames) if i < n else False
        if on and start is None:
            start = i
        if not on and start is not None:
            ranges.append([round(start / fps, 2), round(i / fps, 2)])
            start = None
    report = {"frames": n, "reference_faces": n_refs, "tracks": len(tracks),
              "user_tracks": sum(is_user(t) for t in tracks), "user_time_ranges_s": ranges,
              "blurred_faces_per_frame_max": max(map(len, boxes))}
    out.with_suffix(".faces.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))

    scale = W / DW
    enc = subprocess.Popen([FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-s", f"{W}x{H}",
                            "-r", f"{fps}", "-i", "-", "-i", str(src), "-map", "0:v", "-map", "1:a", "-c:a", "copy",
                            *hevc_args(), "-tag:v", "hvc1",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
                            "-bsf:v", "hevc_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1"
                            ":video_full_range_flag=0", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    masks = []
    for i, (y, u, v, raw) in enumerate(frames_yuv(src, W, H)):
        boxes_i = [grow(b, scale, W, H) for b in boxes[i]] if i < n else []
        keep_i = [grow(b, scale, W, H) for b in user_boxes[i]] if i < n else []
        masks.append([list(b) for b in boxes_i])
        if boxes_i:
            y0_, u0_, v0_ = y.copy(), u.copy(), v.copy()
            cap = caption_mask(y0_, u0_, v0_)
            for x0, y0, x1, y1 in boxes_i:
                blur(y, x0, y0, x1, y1)
                blur(u, x0 // 2, y0 // 2, x1 // 2, y1 // 2)
                blur(v, x0 // 2, y0 // 2, x1 // 2, y1 // 2)
            for x0, y0, x1, y1 in keep_i:  # the user's face is never blurred, even where boxes overlap
                y[y0:y1, x0:x1] = y0_[y0:y1, x0:x1]
                u[y0 // 2:y1 // 2, x0 // 2:x1 // 2] = u0_[y0 // 2:y1 // 2, x0 // 2:x1 // 2]
                v[y0 // 2:y1 // 2, x0 // 2:x1 // 2] = v0_[y0 // 2:y1 // 2, x0 // 2:x1 // 2]
            y[cap] = y0_[cap]  # captions/flags on top of a blurred face stay sharp
            capc = cap[::2, ::2]
            u[capc], v[capc] = u0_[capc], v0_[capc]
        enc.stdin.write(raw.tobytes())
    enc.stdin.close()
    enc.wait()
    out.with_suffix(".boxes.json").write_text(json.dumps(masks), encoding="utf-8")  # for the outside-blur check
    print(f"OK {out}")


def hevc_args():
    """10-bit HEVC: NVENC if this ffmpeg+GPU can, else libx265 (slower, same visual result)."""
    ok = subprocess.run([FFMPEG, "-v", "error", "-f", "lavfi", "-i", "color=s=256x256:d=0.1", "-pix_fmt", "p010le",
                         "-c:v", "hevc_nvenc", "-f", "null", "-"], capture_output=True).returncode == 0
    if ok:
        return ["-c:v", "hevc_nvenc", "-profile:v", "main10", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", "17", "-b:v", "0"]
    return ["-c:v", "libx265", "-pix_fmt", "yuv420p10le", "-preset", "medium", "-crf", "18"]


def _selfcheck():
    assert abs(iou((0, 0, 10, 10), (5, 0, 10, 10)) - 1 / 3) < 1e-6
    t = mark_users(track([[((0, 0, 10, 10), 0.6)], [((1, 0, 10, 10), 0.55)], [], [((2, 0, 10, 10), 0.1)]]))
    assert len(t) == 1 and is_user(t[0])  # 2 of 3 clear matches, one very sure
    flash = mark_users(track([[((0, 0, 10, 10), 0.35)]]))
    assert not is_user(flash[0])  # one-frame lookalike stays blurred
    # user track, 10-frame gap, then the same spot with poor matches (face turned) -> still the user
    seq = [[((0, 0, 40, 40), 0.6)]] * 6 + [[]] * 10 + [[((5, 2, 40, 40), 0.1)]] * 3
    ts = mark_users(track(seq))
    assert len(ts) == 2 and all(is_user(x) for x in ts), [(len(x["frames"]), x["user"]) for x in ts]
    other = mark_users(track([[((50, 50, 10, 10), 0.1)], [((50, 50, 10, 10), 0.1)], [], [((51, 50, 10, 10), None)]]))
    b = blur_boxes(other, 10)
    assert all(b[i] for i in range(0, 8)) and not b[8], [len(x) for x in b]  # gap filled, held 4 frames after
    assert not any(blur_boxes(mark_users(track([[((9, 9, 10, 10), 0.1)]])), 3))  # single hit: not a face
    ht = mark_users(apply_hints((track([[((60, 40, 10, 10), 0.2)]] * 4 + [[((10, 40, 10, 10), 0.2)]])),
                                [{"start": 0, "end": 1, "x": 0.65, "y": 0.45}], 30, 100, 100))
    assert [t["user"] for t in ht] == [True, False], [t["user"] for t in ht]  # only the hinted spot
    # seed ends, crowd face A starts nearby, then B starts near A's end: only A becomes the user
    seq = [[((0, 0, 40, 40), 0.6)]] * 6 + [[((10, 0, 40, 40), 0.0)]] * 3 + [[((20, 0, 40, 40), 0.0)]] * 3
    ch = mark_users([{"frames": {i: seq[i][0] for i in r}} for r in (range(0, 6), range(6, 9), range(9, 12))])
    assert [t["user"] for t in ch] == [True, True, False], [t["user"] for t in ch]
    cut = mark_users([{"frames": {i: seq[i][0] for i in r}} for r in (range(0, 6), range(6, 9))], cuts=[6])
    assert [t["user"] for t in cut] == [True, False]  # no link across a cut


if __name__ == "__main__":
    _selfcheck()
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--models-dir", default=str(MODELS), help="folder with the YuNet + SFace .onnx files")
    ap.add_argument("--ref-dir", help="folder of short clips of the person whose face stays visible (optional)")
    ap.add_argument("--hints", help="json file with user_face_hints / cuts / no_blur_ranges (see apply_hints)")
    a = ap.parse_args()
    MODELS, REF_DIR = Path(a.models_dir), a.ref_dir
    cfg = json.loads(Path(a.hints).read_text(encoding="utf-8")) if a.hints else {}
    main(a.video, cfg.get("user_face_hints", []), cfg.get("cuts", []), cfg.get("no_blur_ranges", []))
