"""용도: 스토리보드 -> CapCut 등 수동 편집기용 묶음 폴더. (선택 기능: CapCut을 쓸 때만)
  clips/NN_<원본>_use<in>-<out>_src<a>-<b>.mp4  원본 비율·소리 그대로, 앞뒤 ±pad초, 재인코딩 없음
  full_nosub.mp4   자막 없는 전체 영상 (render_storyboard.py로 렌더)
  captions.srt     <render-dir>/<name>.srt 복사 (먼저 렌더해 둘 것)
  <name>.mp4       현재 렌더본(참고용)
  script.md        --script 로 넘긴 대본(선택)

사용 예:
  python capcut_pack.py storyboard.json --dest content-kit/edit/my_reel/capcut_pack --render-dir content-kit/edit/my_reel/out
  python capcut_pack.py storyboard.json --pad 2 --script content-kit/scripts/my_reel.md
같은 폴더에 render_storyboard.py 가 있어야 한다. 원본은 읽기만 한다.
"""
import argparse, json, shutil, subprocess
from pathlib import Path

import render_storyboard as render
from render_storyboard import FFPROBE, resolve, run


def probe(path, entries, stream=None):
    args = [FFPROBE, "-v", "error", "-show_entries", entries, "-of", "csv=p=0", str(path)]
    if stream:
        args[1:1] = ["-select_streams", stream]
    return subprocess.run(args, capture_output=True, text=True).stdout.strip().splitlines()


def main(sb_path, pad, dest, render_dir, script=None):
    sb_path = Path(sb_path).resolve()
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    name = sb["output"]
    dst = Path(dest)
    render.OUT_DIR = Path(render_dir).resolve()
    if (dst / "clips").exists():  # 예전 컷 목록은 지우지 않고 옆으로 옮겨 둔다(덮어쓰기 전 백업)
        import time
        (dst / "clips").rename(dst / f"clips_old_{time.strftime('%Y%m%d_%H%M%S')}")
    (dst / "clips").mkdir(parents=True)

    for i, s in enumerate(sb["shots"], 1):
        src = resolve(s["source"], sb_path.parent)
        dur = float(probe(src, "format=duration")[0])
        a, b = max(0.0, float(s["in"]) - pad), min(dur, float(s["out"]) + pad)
        out = dst / "clips" / f"{i:02}_{src.stem}_use{s['in']:g}-{s['out']:g}_src{a:g}-{b:.3g}.mp4"
        vcodec = probe(src, "stream=codec_name", "v:0")[0]
        audio = ["-map", "0:a:0"] if probe(src, "stream=index", "a") else []
        # stream copy: start snaps to the keyframe at/before a (clip may start a little earlier)
        run(["-ss", a, "-i", src, "-t", round(b - a, 3), "-map", "0:v:0", *audio, "-c", "copy",
             *(["-tag:v", "hvc1"] if vcodec == "hevc" else []), "-movflags", "+faststart", out])
        print(f"clip {out.name}")

    nosub = {**sb, "output": f"{name}_nosub", "captions": [],
             "shots": [{k: v for k, v in s.items() if k not in ("subtitle", "subtitle_position")} for s in sb["shots"]]}
    tmp_sb = sb_path.with_name(f"_{name}_nosub.json")
    tmp_sb.write_text(json.dumps(nosub, ensure_ascii=False), encoding="utf-8")
    try:
        render.render(tmp_sb)
    finally:
        tmp_sb.unlink()
    shutil.move(render.OUT_DIR / f"{name}_nosub.mp4", dst / "full_nosub.mp4")
    (render.OUT_DIR / f"{name}_nosub.srt").unlink(missing_ok=True)

    srt, mp4 = render.OUT_DIR / f"{name}.srt", render.OUT_DIR / f"{name}.mp4"
    if not srt.exists():
        raise SystemExit(f"{srt} 없음: 먼저 render_storyboard.py 로 렌더하세요")
    if srt.stat().st_mtime < sb_path.stat().st_mtime:
        print(f"warning: {srt.name} is older than the storyboard; re-render first for an up-to-date srt")
    shutil.copy2(srt, dst / "captions.srt")
    shutil.copy2(mp4, dst / f"{name}.mp4")
    if script and Path(script).exists():
        shutil.copy2(script, dst / "script.md")
    cover = render.OUT_DIR / f"{name}_cover.png"  # only clips/ is wiped; cover.png is refreshed, never deleted
    if cover.exists():
        shutil.copy2(cover, dst / "cover.png")
    print(f"OK {dst}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("storyboard")
    ap.add_argument("--pad", type=float, default=2.0)
    ap.add_argument("--dest", required=True, help="bundle folder to create")
    ap.add_argument("--render-dir", default="out", help="where render_storyboard.py wrote <name>.mp4/.srt")
    ap.add_argument("--script", help="optional script/markdown to copy as script.md")
    a = ap.parse_args()
    main(a.storyboard, a.pad, a.dest, a.render_dir, a.script)
