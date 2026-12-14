"""용도: 녹음 목소리 정리(저역 컷·잡음 제거·컴프레서·라우드니스 맞춤) + 선택: 효과음 배치 믹스 + 라우드니스 측정.

사용 예:
  python audio_cleanup.py voice.m4a voice_clean.wav                         # 목소리 정리, -16 LUFS
  python audio_cleanup.py voice.m4a voice_clean.wav --lufs -14 --before-after compare.wav
  python audio_cleanup.py voice.m4a mix.wav --sfx sfx.json                  # 효과음까지 믹스
    sfx.json = [{"file": "sfx/whoosh.wav", "at": 2.2, "db": -25}, {"file": "sfx/pop.wav", "at": 3.75, "db": -21}]
  python audio_cleanup.py --measure final.mp4                               # 라우드니스(LUFS)·피크만 측정
출력 파일이 이미 있으면 멈춘다(덮어쓰기 금지). 효과음은 라이선스 확인된 것만 쓴다.
필요: ffmpeg.
"""
import argparse, json, subprocess, sys
from pathlib import Path

VOICE_CHAIN = ("highpass=f=80,afftdn=nr=12:nf=-50:tn=1,"
               "acompressor=threshold=-22dB:ratio=3:attack=5:release=120:makeup=2")


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def clean(src, dst, lufs=-16.0, chain=VOICE_CHAIN):
    ff("-i", src, "-vn", "-af", f"{chain},loudnorm=I={lufs}:TP=-1.5:LRA=7", "-ar", 48000, "-c:a", "pcm_s16le", dst)


def before_after(raw, cleaned, out, secs=8.0):
    """처음 secs초 원본 -> 0.5초 쉼 -> 같은 구간 정리본. 귀로 비교용."""
    ff("-i", raw, "-i", cleaned, "-filter_complex",
       f"[0:a]atrim=0:{secs},aresample=48000,aformat=channel_layouts=mono,apad=pad_dur=0.5[r];"
       f"[1:a]atrim=0:{secs},aformat=channel_layouts=mono[c];[r][c]concat=n=2:v=0:a=1", out)


def sfx_graph(events):
    """events=[{file,at,db}] -> filter_complex 문자열. 입력 0은 본 오디오, 1..n은 효과음."""
    fl = [f"[{i + 1}]adelay={int(e['at'] * 1000)}|{int(e['at'] * 1000)},volume={e.get('db', -24)}dB,"
          f"aformat=channel_layouts=stereo[s{i}]" for i, e in enumerate(events)]
    fl.append("[0]" + "".join(f"[s{i}]" for i in range(len(events))) +
              f"amix=inputs={len(events) + 1}:normalize=0:duration=first,alimiter=limit=0.84:attack=5:release=60:level=disabled[o]")
    return ";".join(fl)


def mix_sfx(base, events, dst, base_dir):
    ins = ["-i", base]
    for e in events:
        ins += ["-i", (base_dir / e["file"]).resolve()]
    ff(*ins, "-filter_complex", sfx_graph(events), "-map", "[o]", "-ar", 48000, dst)


def measure(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, errors="ignore").stderr
    return r[r.rfind("Summary"):]


def _selfcheck():
    g = sfx_graph([{"file": "a.wav", "at": 1.5, "db": -20}])
    assert "[1]adelay=1500|1500,volume=-20dB" in g and "amix=inputs=2" in g, g


if __name__ == "__main__":
    _selfcheck()
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--lufs", type=float, default=-16.0)
    ap.add_argument("--chain", default=VOICE_CHAIN, help="ffmpeg audio filter chain before loudnorm")
    ap.add_argument("--sfx", help="json list of {file, at, db}")
    ap.add_argument("--before-after", help="write a raw-vs-clean comparison wav")
    ap.add_argument("--measure", action="store_true")
    a = ap.parse_args()
    if a.measure:
        print(measure(a.src))
        sys.exit()
    if not a.dst:
        sys.exit("dst 필요")
    if Path(a.dst).exists():
        sys.exit(f"{a.dst} 이미 있음: 덮어쓰지 않음")
    target = a.dst
    if a.sfx:
        target = str(Path(a.dst).with_name(Path(a.dst).stem + "_voice.wav"))
    clean(a.src, target, a.lufs, a.chain)
    if a.before_after:
        before_after(a.src, target, a.before_after)
    if a.sfx:
        sfx_path = Path(a.sfx)
        mix_sfx(target, json.loads(sfx_path.read_text(encoding="utf-8")), a.dst, sfx_path.parent)
    print(measure(a.dst))
    print(f"OK {a.dst}")
