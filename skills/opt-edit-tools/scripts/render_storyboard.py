"""용도: 스토리보드(.json/.yaml) -> 세로 릴스 mp4 + srt. ffmpeg로 컷·9:16 크롭·오디오 믹스(내레이션·BGM 덕킹)·자막 번인.
원본 영상은 읽기만 한다. 결과는 --out-dir(기본: 현재 폴더의 out/)에 새 파일로 쓴다.

사용 예:
  python render_storyboard.py storyboard.json
  python render_storyboard.py storyboard.json --preview              # 540x960 빠른 미리보기 -> out/<name>_preview.mp4
  python render_storyboard.py storyboard.json --preview --range 9-14 # 타임라인 9~14초만
  python render_storyboard.py storyboard.json --out-dir content-kit/edit/my_reel/out
  python render_storyboard.py --make-test-media                      # test_media/ 에 합성 테스트 클립

스토리보드 키: output, shots[{source,in,out,crop_x,crop_y,keep_original_audio,volume,subtitle,subtitle_position,
  subtitle_style("box"),hblur}], captions[{start,end,text,position,style}], narration[{file,start,volume}],
  music{file,volume,duck}, settings{font,font_variation,font_size,outline,shadow,highlight{words,color},box{...},
  safe_top,safe_bottom}. 경로는 스토리보드 파일 기준 상대 경로 가능.
필요: ffmpeg/ffprobe, Pillow (YAML이면 PyYAML).
인코더: NVIDIA NVENC가 되면 자동 사용, 아니면 libx264 (RENDER_X264=1 이면 libx264 강제).
"""
import glob, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = Path.cwd() / "out"  # --out-dir 로 바꿈


def first_existing(*paths):
    """OS마다 기본 폰트 위치가 달라서 처음 찾은 것을 쓴다. 못 찾으면 settings.font 로 지정해야 한다."""
    return next((p for p in paths if Path(p).exists()), paths[0])


DEFAULTS = {
    "width": 1080, "height": 1920, "fps": 30,
    "font": first_existing("C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                           "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    "emoji_font": first_existing("C:/Windows/Fonts/seguiemj.ttf", "/System/Library/Fonts/Apple Color Emoji.ttc",
                                 "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"),
    "font_size": 72, "outline": 6, "max_text_width": 0.85,
    "safe_top": 0.20, "safe_bottom": 0.80,  # subtitles stay inside this band (IG UI covers the rest)
}
POSITIONS = {"upper": 0.30, "center": 0.50, "lower": 0.70}
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF]")
JOINERS = "️‍"
FLAG = re.compile("[🇦-🇿]{2}")  # Segoe UI Emoji has no flags -> Twemoji PNG
TWEMOJI = "https://cdn.jsdelivr.net/gh/jdecked/twemoji@15.1.0/assets/72x72/{}.png"  # CC-BY 4.0
BOX = {"font_size": 68, "color": "#111111", "fill": "#FFFFFF", "radius": 24, "pad": [28, 16]}


def find_tool(name):
    hit = shutil.which(name)
    if hit:
        return hit
    pats = [os.path.expandvars(rf"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\*\bin\{name}.exe")]
    for p in pats:
        found = glob.glob(p)
        if found:
            return found[0]
    sys.exit(f"{name} not found. 설치: Windows `winget install --id Gyan.FFmpeg -e` / macOS `brew install ffmpeg`")


FFMPEG, FFPROBE = find_tool("ffmpeg"), find_tool("ffprobe")


def run(args):
    r = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *map(str, args)])
    if r.returncode:
        sys.exit(f"ffmpeg failed: {' '.join(map(str, args))}")


def is_hdr(path):
    out = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=color_transfer", "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout
    return out.strip() in ("arib-std-b67", "smpte2084")  # iPhone HLG / HDR10


_NVENC = None


def nvenc_ok():
    global _NVENC
    if _NVENC is None:
        _NVENC = not os.environ.get("RENDER_X264") and subprocess.run(
            [FFMPEG, "-v", "error", "-f", "lavfi", "-i", "color=s=256x256:d=0.1", "-c:v", "h264_nvenc", "-f", "null", "-"],
            capture_output=True).returncode == 0
    return _NVENC


def venc(stage):
    """Video encoder args. stage: part (intermediate, near-lossless), final, preview.
    NVENC cq values picked to match libx264 crf 16/20 (SSIM check in README)."""
    if nvenc_ok():
        return {"part": ["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", 16, "-b:v", 0],
                "final": ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", 21, "-b:v", 0,
                          "-profile:v", "high"],
                "preview": ["-c:v", "h264_nvenc", "-preset", "p1", "-rc", "vbr", "-cq", 27, "-b:v", 0]}[stage]
    return {"part": ["-c:v", "libx264", "-preset", "veryfast", "-crf", 16],
            "final": ["-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", 20],
            "preview": ["-c:v", "libx264", "-preset", "ultrafast", "-crf", 27]}[stage]


def has_audio(path):
    out = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "a", "-show_entries",
                          "stream=index", "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout
    return bool(out.strip())


def load(path):
    text = Path(path).read_text(encoding="utf-8")
    if path.lower().endswith((".yaml", ".yml")):
        import yaml  # PyYAML 6 is installed; JSON works without it
        return yaml.safe_load(text)
    return json.loads(text)


def resolve(p, base):
    p = Path(p)
    return p if p.is_absolute() else (base / p).resolve()


# ---------- subtitles (Pillow: libass draws emoji as monochrome outlines) ----------
def segments(line):
    """Split into ("txt"|"emo"|"flag", text) runs; drop VS16/ZWJ (no shaping without raqm)."""
    out, i = [], 0
    while i < len(line):
        if FLAG.match(line, i):
            out.append(["flag", line[i:i + 2]])
            i += 2
            continue
        ch = line[i]
        i += 1
        if ch in JOINERS:
            continue
        kind = "emo" if EMOJI.match(ch) else "txt"
        if out and out[-1][0] == kind:
            out[-1][1] += ch
        else:
            out.append([kind, ch])
    return out


def flag_png(pair, size):
    """Twemoji flag, cached in assets/emoji/ (downloaded once)."""
    from PIL import Image
    name = "-".join(f"{ord(c):x}" for c in pair)
    f = HERE / "assets" / "emoji" / f"{name}.png"  # 처음 한 번 내려받아 캐시
    if not f.exists():
        import urllib.request
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(TWEMOJI.format(name), f)
        except OSError:
            print(f"warning: flag {name} unavailable, dropped")
            return None
    return Image.open(f).convert("RGBA").resize((size, size), Image.LANCZOS)


def subtitle_png(text, pos, cfg, path, style=None):
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    box = {**BOX, **cfg.get("box", {})} if style == "box" else None
    W, H = cfg["width"], cfg["height"]
    size = box["font_size"] if box else cfg["font_size"]
    font = ImageFont.truetype(cfg["font"], size)
    if cfg.get("font_variation"):  # variable fonts (e.g. TikTok Sans "Bold")
        font.set_variation_by_name(cfg["font_variation"])
    efont = ImageFont.truetype(cfg["emoji_font"], size)
    color = box["color"] if box else cfg.get("color", "white")
    outline = 0 if box else cfg["outline"]
    hl = cfg.get("highlight", {})
    hl_words = {w.lower() for w in hl.get("words", [])}

    def seg_w(k, t):
        return size if k == "flag" else (efont if k == "emo" else font).getlength(t)

    width = lambda s: sum(seg_w(k, t) for k, t in segments(s))

    lines = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split():
            trial = f"{cur} {word}".strip()
            if cur and width(trial) > W * cfg["max_text_width"] - (2 * box["pad"][0] if box else 0):
                lines.append(cur)
                cur = word
            else:
                cur = trial
        lines.append(cur)

    lh = int(size * 1.25)
    block = lh * len(lines)
    cy = POSITIONS.get(pos, pos if isinstance(pos, (int, float)) else 0.70) * H
    top = min(max(cy - block / 2, cfg["safe_top"] * H), cfg["safe_bottom"] * H - block)

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if box:  # one rounded box around the whole block
        px, py = box["pad"]
        bw = max(width(l) for l in lines) + 2 * px
        ImageDraw.Draw(img).rounded_rectangle(
            [(W - bw) / 2, top - py, (W + bw) / 2, top + block + py], box["radius"], fill=box["fill"])
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i, line in enumerate(lines):
        x = (W - width(line)) / 2
        y = top + i * lh + size * 1.05  # baseline
        for k, t in segments(line):
            if k == "flag":
                im = flag_png(t, int(size * 0.95))
                if im:
                    layer.alpha_composite(im, (int(x), int(y - size * 0.9)))
            elif k == "emo":
                d.text((x, y), t, font=efont, anchor="ls", embedded_color=True)
            else:  # word by word so one word can take the highlight colour
                xx = x
                # split "¡Hola!" into "¡" "Hola" "!" so only the word itself is highlighted
                for w in re.split(r"(\s+|[¡!¿?.,…:;\"'])", t):
                    c = hl.get("color", color) if w.lower() in hl_words else color
                    if w.strip():
                        d.text((xx, y), w, font=font, anchor="ls", fill=c,
                               stroke_width=outline, stroke_fill="black")
                    xx += font.getlength(w)
            x += seg_w(k, t)
    if cfg.get("shadow") and not box:  # soft drop shadow: 0 3px 6px rgba(0,0,0,.45)
        a = layer.getchannel("A").point(lambda v: int(v * 0.45)).filter(ImageFilter.GaussianBlur(3))
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh.putalpha(a)
        img.alpha_composite(sh, (0, 3))
    img.alpha_composite(layer)
    img.save(path)
    return top + block / 2  # block centre y, for the box pop animation


def srt_time(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


# ---------- pipeline ----------
def clip_range(sb, a, b):
    """Storyboard limited to timeline [a, b): shots trimmed, captions/narration shifted by -a."""
    shots, t = [], 0.0
    for s in sb["shots"]:
        d = float(s["out"]) - float(s["in"])
        lo, hi = max(t, a), min(t + d, b)
        if hi - lo > 1e-3:
            shots.append({**s, "in": float(s["in"]) + lo - t, "out": float(s["in"]) + hi - t})
        t += d
    caps = [{**c, "start": max(0.0, c["start"] - a), "end": min(b, c["end"]) - a}
            for c in sb.get("captions", []) if c["end"] > a and c["start"] < b]
    nars = [{**n, "start": float(n.get("start", 0)) - a} for n in sb.get("narration", [])]
    out = {**sb, "shots": shots, "captions": caps, "narration": nars, "_music_offset": a}
    assert shots, f"range {a}-{b} has no shots"
    return out


def render(sb_path, preview=False, rng=None):
    sb_path = Path(sb_path).resolve()
    sb = load(str(sb_path))
    if rng:
        sb = clip_range(sb, *rng)
    stage = "preview" if preview else "final"
    base = sb_path.parent
    cfg = {**DEFAULTS, **sb.get("settings", {})}
    cfg["font"] = str(resolve(cfg["font"], base))  # storyboard-relative font paths
    W, H, fps = cfg["width"], cfg["height"], cfg["fps"]
    name = sb["output"] + ("_preview" if preview else "") + (f"_{rng[0]:g}-{rng[1]:g}" if rng else "")
    out_dir = OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f"reel_{name}_"))

    parts, subs, t = [], [], 0.0
    for i, s in enumerate(sb["shots"]):
        src = resolve(s["source"], base)
        if not src.exists():
            sys.exit(f"shot {i}: missing source {src}")
        dur = float(s["out"]) - float(s["in"])
        assert dur > 0, f"shot {i}: out must be > in"
        cx, cy = s.get("crop_x", 0.5), s.get("crop_y", 0.5)
        # every part must share colour metadata: a mismatch makes the caption pass re-init its filters at the cut
        # and drop overlays for a few frames. HDR (iPhone HLG) is tone-mapped to SDR bt709 first.
        # tone-map after scaling down: float zscale on 4K was the slowest step of a render
        hdr = (",zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
               "zscale=t=bt709:m=bt709:r=tv") if is_hdr(src) else ""
        vf = (f"crop=w='min(iw,ih*{W}/{H})':h='min(ih,iw*{H}/{W})':"
              f"x='(iw-ow)*{cx}':y='(ih-oh)*{cy}',scale={W}:{H}{hdr},setsar=1,fps={fps},format=yuv420p,"
              f"setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
        # VFR phone clips (e.g. 59.94 MOV) can come up a frame short; pad so concat stays on the caption clock
        vf += f",setpts=N/({fps}*TB),tpad=stop_mode=clone:stop_duration=0.1"
        if s.get("hblur"):  # horizontal motion blur, for a whip feel on a cut
            vf += f",gblur=sigma={s['hblur']}:sigmaV=0.5"
        keep = s.get("keep_original_audio", False) and has_audio(src)
        # PCM in mkv: per-shot AAC priming piled up ~20 ms per cut and drifted audio behind video
        part = tmp / f"shot{i}.mkv"
        audio_in = [] if keep else ["-f", "lavfi", "-t", dur, "-i", "anullsrc=r=48000:cl=stereo"]
        af = f"volume={s.get('volume', 1.0)}" if keep else "anull"
        run(["-ss", s["in"], "-t", dur, "-i", src, *audio_in,
             "-map", "0:v:0", "-map", "0:a:0" if keep else "1:a:0",
             "-vf", vf, "-af", f"{af},aresample=48000,aformat=channel_layouts=stereo,apad",
             *venc("preview" if preview else "part"),
             "-c:a", "pcm_s16le", "-t", dur, "-frames:v", round(dur * fps), part])
        parts.append(part)
        if s.get("subtitle"):
            subs.append((t, t + dur, s["subtitle"], s.get("subtitle_position", "lower"), s.get("subtitle_style")))
        t += dur
    total = t
    # absolute-time sentence captions (e.g. converted Whisper output)
    subs += [(float(c["start"]), float(c["end"]), c["text"], c.get("position", "lower"), c.get("style"))
             for c in sb.get("captions", [])]
    subs.sort(key=lambda x: x[0])

    concat = tmp / "list.txt"
    concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    joined = tmp / "joined.mkv"
    run(["-f", "concat", "-safe", 0, "-i", concat, "-c", "copy", joined])

    # audio pass (own ffmpeg run: amix in the same graph as looped subtitle PNGs desyncs narration)
    inputs, fc, n = ["-i", joined], [], 1
    mix = ["[0:a]"]
    for k, nar in enumerate(sb.get("narration", [])):
        inputs += ["-i", resolve(nar["file"], base)]
        st = float(nar.get("start", 0))
        cut = f"atrim=start={-st:.3f},asetpts=PTS-STARTPTS," if st < 0 else ""  # --range began mid-narration
        fc.append(f"[{n}:a]{cut}volume={nar.get('volume', 1.0)},adelay={int(max(0, st) * 1000)}:all=1[n{k}]")
        mix.append(f"[n{k}]")
        n += 1
    if sb.get("music"):
        m = sb["music"]
        inputs += ["-stream_loop", -1, "-i", resolve(m["file"], base)]
        mo = sb.get("_music_offset", 0)
        fc.append(f"[{n}:a]volume={m.get('volume', 0.15)},atrim={mo:.3f}:{mo + total:.3f},asetpts=PTS-STARTPTS[mus]")
        nars = mix[1:]
        if m.get("duck") and nars:
            # duck BGM only while narration plays; apad keeps the key alive so music doesn't end with it
            fc.append(f"{''.join(nars)}amix=inputs={len(nars)}:normalize=0,asplit=2[nar][key]")
            fc.append("[key]apad[keyp]")
            fc.append("[mus][keyp]sidechaincompress=threshold=0.02:ratio=10:attack=20:release=400[musd]")
            mix = ["[0:a]", "[nar]", "[musd]"]
        else:
            mix.append("[mus]")
    fc.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0,alimiter=limit=0.95[aout]")
    mixed = tmp / "mix.wav"
    run([*inputs, "-filter_complex", ";".join(fc), "-map", "[aout]", "-ar", 48000, "-t", f"{total:.3f}", mixed])

    # video pass: subtitle overlays + mixed audio
    # -r before -i: take joined frames at exact 1/fps steps (concat leaves tiny pts gaps that shifted captions a frame)
    inputs, fc = ["-r", fps, "-i", joined, "-i", mixed], ["[0:v]null[base]"]
    v, n = "[base]", 2
    for k, (a, b, text, pos, style) in enumerate(subs):
        png = tmp / f"sub{k}.png"
        subtitle_png(text, pos, cfg, png, style)
        # crop the full-frame PNG to its text box: blending 1080x1920 RGBA per caption per frame was most of the render time
        from PIL import Image
        im = Image.open(png)
        x0, y0, x1, y1 = im.getbbox() or (0, 0, 1, 1)
        im.crop((x0, y0, x1, y1)).save(png)
        inputs += ["-framerate", fps, "-loop", 1, "-t", f"{total:.3f}", "-i", png]  # still frame, looped
        lab = "[vout]" if k == len(subs) - 1 else f"[v{k}]"
        # half-open [a,b): back-to-back captions must never share a frame
        fa, fb = (round(x * fps) / fps - 0.5 / fps for x in (a, b))  # snap to frames, test mid-gap: no float edge cases
        on = f"enable='gte(t,{fa:.4f})*lt(t,{fb:.4f})'"
        if style == "box":  # hook box pop: scale 0.9->1.0 over 150 ms around the box centre
            s = f"min(1,0.9+0.1*max(0,t-{a:.3f})/0.15)"
            fc.append(f"[{n}:v]scale=w='iw*{s}':h='ih*{s}':eval=frame[p{k}]")
            fc.append(f"{v}[p{k}]overlay=x='{(x0 + x1) / 2:.1f}-overlay_w/2':y='{(y0 + y1) / 2:.1f}-overlay_h/2':"
                      f"eval=frame:{on}{lab}")
        else:
            fc.append(f"{v}[{n}:v]overlay={x0}:{y0}:{on}{lab}")
        v, n = lab, n + 1
    if not subs:
        fc.append("[base]null[vout]")
    if preview:  # captions are laid out for full size; shrink only at the end
        fc[-1] = fc[-1][:-len("[vout]")] + "[full]" if fc[-1].endswith("[vout]") else fc[-1]
        fc.append(f"[full]scale={W // 2}:{H // 2}[vout]")

    out = out_dir / f"{name}.mp4"
    run([*inputs, "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "1:a",
         *venc(stage),
         "-r", fps, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", 48000,
         "-t", f"{total:.3f}", "-movflags", "+faststart", out])

    srt = out_dir / f"{name}.srt"
    srt.write_text("".join(f"{i + 1}\n{srt_time(a)} --> {srt_time(b)}\n{text}\n\n"
                           for i, (a, b, text, *_) in enumerate(subs)),
                   encoding="utf-8-sig")  # BOM: Korean-Windows players otherwise read it as CP949 (é -> 챕)
    if not os.environ.get("KEEP_TMP"):  # set KEEP_TMP=1 to inspect parts
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"OK {out} ({total:.1f}s)\n   {srt}")


def make_test_media():
    d = Path.cwd() / "test_media"
    d.mkdir(exist_ok=True)
    run(["-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=30:d=6", "-f", "lavfi", "-i", "sine=f=440:d=6",
         "-c:v", "libx264", "-c:a", "aac", "-shortest", d / "clip_a.mp4"])
    run(["-f", "lavfi", "-i", "smptebars=s=1920x1080:r=30:d=6", "-f", "lavfi", "-i", "sine=f=660:d=6",
         "-c:v", "libx264", "-c:a", "aac", "-shortest", d / "clip_b.mp4"])
    run(["-f", "lavfi", "-i", "mandelbrot=s=1280x720:r=30", "-t", 6, "-c:v", "libx264", d / "clip_c_noaudio.mp4"])
    run(["-f", "lavfi", "-i", "sine=f=220:d=3", "-c:a", "aac", d / "narration.m4a"])
    run(["-f", "lavfi", "-i", "sine=f=330:d=4,volume=0.8", "-c:a", "aac", d / "music.m4a"])
    print(f"test media in {d}")


def _selfcheck():
    sb = {"shots": [{"source": "a", "in": 0, "out": 5}, {"source": "b", "in": 10, "out": 13}],
          "captions": [{"start": 4, "end": 6, "text": "x"}, {"start": 7, "end": 8, "text": "y"}]}
    r = clip_range(sb, 4.5, 6.5)
    assert [(s["source"], s["in"], s["out"]) for s in r["shots"]] == [("a", 4.5, 5), ("b", 10, 11.5)], r["shots"]
    assert [(c["start"], c["end"]) for c in r["captions"]] == [(0.0, 1.5)], r["captions"]


if __name__ == "__main__":
    import argparse
    _selfcheck()
    if sys.argv[1:] == ["--make-test-media"]:
        make_test_media()
        sys.exit()
    ap = argparse.ArgumentParser(usage=__doc__)
    ap.add_argument("storyboard")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--range", help="start-end seconds of the timeline, e.g. 9-14")
    ap.add_argument("--out-dir", help="output folder (default ./out)")
    a = ap.parse_args()
    if a.out_dir:
        OUT_DIR = Path(a.out_dir).resolve()
    render(a.storyboard, a.preview, tuple(map(float, a.range.split("-"))) if a.range else None)
