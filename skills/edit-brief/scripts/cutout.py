"""용도: 사진 배경 제거(누끼) -> 투명 PNG. 커버·모션그래픽에 인물/물건을 얹을 때.
가장자리 흰 테두리가 남으면 --soften 으로 알파를 1px 깎고 살짝 흐린다.

사용 예:
  python cutout.py in_dir out_dir                         # in_dir 의 png/jpg 전부, 기본 모델
  python cutout.py in_dir out_dir --model birefnet-portrait --soften
이미 있는 출력 파일은 건너뛴다(덮어쓰기 안 함). 첫 실행 때 rembg가 모델을 내려받는다(수백 MB).
필요: rembg, Pillow (pip install "rembg[cpu]" pillow). 모델 라이선스는 rembg 저장소에서 확인.
"""
import argparse, time
from pathlib import Path

from PIL import Image, ImageFilter


def soften(im):
    a = im.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
    im.putalpha(a)
    return im


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("in_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--model", default="u2net", help="rembg model, e.g. u2net, isnet-general-use, birefnet-portrait")
    ap.add_argument("--soften", action="store_true")
    a = ap.parse_args()
    from rembg import new_session, remove  # 무거운 import는 실행할 때만
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    s = new_session(a.model)
    for p in sorted(x for x in Path(a.in_dir).iterdir() if x.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")):
        dst = out / f"{p.stem}.png"
        if dst.exists():
            continue
        t = time.time()
        im = remove(Image.open(p), session=s)
        (soften(im) if a.soften else im).save(dst)
        print(p.name, round(time.time() - t, 1), "s", flush=True)
