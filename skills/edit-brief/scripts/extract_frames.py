"""용도: 검수용 프레임 추출 / 컷(장면 전환) 시점 찾기 / 밀착 인화(contact sheet). 렌더 결과를 눈으로 확인할 때 쓴다.

사용 예:
  python extract_frames.py video.mp4 --times 0.5 3 7.2          # 지정 시각 프레임 -> frames/<이름>_t0.50.jpg ...
  python extract_frames.py video.mp4 --every 2                  # 2초마다
  python extract_frames.py video.mp4 --scenes [--threshold 8]   # 컷 시점 출력 + 각 컷 직후 프레임
  python extract_frames.py video.mp4 --every 1 --sheet          # 한 장짜리 contact sheet 도 만듦 (Pillow 필요)
  --out-dir 로 저장 폴더 지정(기본 ./frames). 원본은 읽기만 한다.
필요: ffmpeg/ffprobe (contact sheet는 Pillow).
"""
import argparse, re, subprocess
from pathlib import Path


def duration(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                         capture_output=True, text=True).stdout.strip()
    return float(out)


def scene_times(video, threshold=8.0):
    """ffmpeg scdet 필터로 컷 시점(초) 목록."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf",
                        f"scdet=threshold={threshold},metadata=print:file=-", "-an", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    return parse_scd(r.stdout)


def parse_scd(text):
    return [float(m) for m in re.findall(r"lavfi\.scd\.time=([\d.]+)", text)]


def grab(video, t, path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                    "-q:v", "3", str(path)], check=True)


def sheet(paths, out, cols=6, w=270):
    from PIL import Image
    ims = [Image.open(p) for p in paths]
    h = round(ims[0].height * w / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * w, rows * h), "black")
    for i, im in enumerate(ims):
        canvas.paste(im.resize((w, h)), ((i % cols) * w, (i // cols) * h))
    canvas.save(out)


def _selfcheck():
    assert parse_scd("frame:3\nlavfi.scd.mafd=9.1\nlavfi.scd.score=12.0\nlavfi.scd.time=1.75\nlavfi.scd.time=3.0\n") == [1.75, 3.0]


if __name__ == "__main__":
    _selfcheck()
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--times", type=float, nargs="+")
    g.add_argument("--every", type=float)
    g.add_argument("--scenes", action="store_true")
    ap.add_argument("--threshold", type=float, default=8.0)
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--out-dir", default="frames")
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    if a.times:
        ts = a.times
    elif a.every:
        d = duration(a.video)
        ts = [i * a.every for i in range(int(d // a.every) + 1)]
    else:
        ts = scene_times(a.video, a.threshold)
        print("cuts:", " ".join(f"{t:.2f}" for t in ts))
        ts = [0.0] + [t + 0.05 for t in ts]
    stem = Path(a.video).stem
    paths = []
    for t in ts:
        p = out / f"{stem}_t{t:07.2f}.jpg"
        grab(a.video, t, p)
        paths.append(p)
    if a.sheet and paths:
        sheet(paths, out / f"{stem}_sheet.jpg")
    print(f"OK {len(paths)} frames -> {out}")
