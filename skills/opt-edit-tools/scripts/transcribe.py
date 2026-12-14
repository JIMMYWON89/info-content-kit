"""용도: 내레이션(wav/m4a/mp3/mp4) -> 문장·단어 타임스탬프 JSON + 스토리보드에 바로 붙일 captions[] (whisper.cpp 사용).
오인식은 사람이 고친다. 모델·실행 파일은 이 스크립트에 포함되지 않으니 직접 받아서 경로를 넘긴다.

사용 예:
  python transcribe.py narration.m4a --whisper path/to/whisper-cli --model path/to/ggml-small.bin --lang ko
  python transcribe.py narration.m4a --whisper whisper-cli --model ggml-small.bin --lang en --offset 2.0 --max-chars 32
  (GPU 빌드가 따로 있으면 --whisper-gpu 로 넘기면 먼저 시도하고, 실패하면 --whisper 로 대체)
결과: <out-dir>/<이름>.captions.json  -> "captions" 목록을 스토리보드에 복사.
필요: ffmpeg, whisper.cpp 실행 파일(whisper-cli) + ggml 모델 파일.
"""
import argparse, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path


def run(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)])
    if r.returncode:
        sys.exit(f"ffmpeg failed: {' '.join(map(str, args))}")


END = re.compile(r"[.?!…]$")


def words_from(seg_tokens, offset):
    """Whisper tokens -> words. A token starting with a space opens a new word."""
    words = []
    for t in seg_tokens:
        txt = t["text"]
        if txt.startswith("[_") or not txt.strip():
            continue
        a, b = t["offsets"]["from"] / 1000 + offset, t["offsets"]["to"] / 1000 + offset
        if txt.startswith(" ") or not words:
            words.append({"start": a, "end": b, "text": txt.strip(), "p": t.get("p", 1.0)})
        else:
            words[-1]["text"] += txt
            words[-1]["end"] = b
            words[-1]["p"] = min(words[-1]["p"], t.get("p", 1.0))  # weakest token = how sure whisper was of the word
    return words


def chunk(words, max_chars):
    """Group words into short captions: break at sentence end or when the line gets too long."""
    caps, cur = [], []
    for w in words:
        if cur and len(" ".join(x["text"] for x in cur + [w])) > max_chars:
            caps.append(cur)
            cur = []
        cur.append(w)
        if END.search(w["text"]):
            caps.append(cur)
            cur = []
    if cur:
        caps.append(cur)
    return [{"start": round(c[0]["start"], 3), "end": round(c[-1]["end"], 3),
             "text": " ".join(x["text"] for x in c),
             "words": [{**x, "start": round(x["start"], 3), "end": round(x["end"], 3)} for x in c]}
            for c in caps]


def whisper_json(wavs, model, lang, exes):
    """16 kHz mono wavs -> whisper JSON per file. One process for all files, so the model loads once.
    GPU build first, CPU build if it is missing or fails."""
    args = ["-m", str(model), "-l", lang, "-ojf"]
    for w in wavs:
        args += ["-f", str(w)]
    # default beam search on purpose: greedy (-bs 1) repeated words in the Spanish test
    r = None
    for exe in exes:
        if not exe or not (Path(exe).exists() or shutil.which(str(exe))):
            continue
        exe = Path(exe)
        r = subprocess.run([str(exe), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0 and all(Path(f"{w}.json").exists() for w in wavs):
            return [json.loads(Path(f"{w}.json").read_text(encoding="utf-8")) for w in wavs]
        print(f"{exe} failed, trying next build", file=sys.stderr)
    sys.exit(f"whisper failed: {r.stderr[-2000:] if r else 'whisper-cli not found (--whisper)'}")


def to_result(data, offset=0.0, max_chars=32, source="", lang=""):
    sentences, all_words = [], []
    for seg in data["transcription"]:
        ws = words_from(seg["tokens"], offset)
        if ws:
            sentences.append({"start": round(ws[0]["start"], 3), "end": round(ws[-1]["end"], 3),
                              "text": seg["text"].strip(), "words": ws})
            all_words += ws
    return {"source": str(source), "language": lang, "offset": offset,
            "sentences": sentences, "captions": chunk(all_words, max_chars)}


def transcribe(audio, model, lang, exes, offset=0.0, max_chars=32):
    tmp = Path(tempfile.mkdtemp(prefix="stt_"))
    wav = tmp / "in.wav"
    run(["-i", audio, "-vn", "-ar", 16000, "-ac", 1, wav])
    data = whisper_json([wav], model, lang, exes)[0]
    shutil.rmtree(tmp, ignore_errors=True)
    return to_result(data, offset, max_chars, audio, lang)


def _selfcheck():
    toks = [{"text": "[_BEG_]", "offsets": {"from": 0, "to": 0}},
            {"text": " ¿", "offsets": {"from": 80, "to": 80}}, {"text": "Qué", "offsets": {"from": 140, "to": 320}},
            {"text": " tal?", "offsets": {"from": 320, "to": 600}}, {"text": " Hola", "offsets": {"from": 700, "to": 900}}]
    w = words_from(toks, 1.0)
    assert [x["text"] for x in w] == ["¿Qué", "tal?", "Hola"] and w[0]["start"] == 1.08, w
    c = chunk(w, 32)
    assert [x["text"] for x in c] == ["¿Qué tal?", "Hola"], c


if __name__ == "__main__":
    _selfcheck()
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("--model", required=True, help="ggml model file, e.g. ggml-small.bin")
    ap.add_argument("--whisper", default="whisper-cli", help="whisper.cpp CLI (CPU build)")
    ap.add_argument("--whisper-gpu", help="optional GPU build, tried first")
    ap.add_argument("--lang", default="auto", help="language code, e.g. ko, en, ja, es (auto = detect)")
    ap.add_argument("--offset", type=float, default=0.0, help="narration start time in the reel (s)")
    ap.add_argument("--max-chars", type=int, default=32)
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args()
    res = transcribe(a.audio, a.model, a.lang, [a.whisper_gpu, a.whisper], a.offset, a.max_chars)
    out = Path(a.out_dir) / f"{Path(a.audio).stem}.captions.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    for c in res["captions"]:
        print(f"{c['start']:6.2f}-{c['end']:6.2f}  {c['text']}")
    print(f"OK {out}")
