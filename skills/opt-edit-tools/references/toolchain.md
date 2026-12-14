# 편집 툴체인 정리 (opt-edit-tools 참고 문서)

SKILL.md의 "도구 점검" 단계에서 읽는다. 각 도구는 **필요할 때만** 설치한다. 확인 명령은 바로 실행해도 되지만, 설치 명령은 사용자에게 보여 주고 승인받은 뒤에만 실행한다.
버전은 작성 시점 예시다. 설치 전 공식 페이지에서 최신 버전과 라이선스를 확인한다.

## 한눈에

| 도구 | 쓰는 곳 | 필수? | 확인 명령 |
|---|---|---|---|
| ffmpeg / ffprobe | 컷·크롭·인코딩·자막 번인·오디오 정리·프레임 추출 | 직접 렌더하면 필수 | `ffmpeg -version`, `ffprobe -version` |
| Python 3 | `scripts/` 템플릿 실행 | 스크립트 쓰면 필수 | `python --version` (mac/Linux: `python3 --version`) |
| Pillow 등 Python 패키지 | 자막 이미지, 얼굴 블러, 누끼 | 스크립트별 | `python -c "import PIL, cv2, numpy"` |
| whisper.cpp (또는 faster-whisper) | 자막 전사(타임스탬프) | 내레이션 자막 만들 때 | `whisper-cli --help` |
| Node.js | HyperFrames·Remotion | 모션그래픽 쓸 때 | `node --version`, `npx --version` |
| HyperFrames (+GSAP) | HTML 기반 모션그래픽·애니메이션 자막 | 선택 | `npx hyperframes --version` |
| Remotion | React 기반 모션그래픽 | 선택 | 프로젝트 폴더에서 `npx remotion --version` |
| CapCut | 손으로 미세 편집·템플릿 | 선택 | 앱 설치 여부를 사용자에게 확인 |
| NVIDIA NVENC | GPU 인코딩(빠른 렌더) | 선택(자동 감지) | `ffmpeg -hide_banner -encoders \| findstr nvenc` (mac/Linux: `grep nvenc`) |

---

## ffmpeg / ffprobe
- **용도**: 원본 구간 자르기, 16:9→9:16 크롭(늘리지 않음), 30fps·H.264+AAC 인코딩, 자막 PNG 오버레이(번인), 내레이션·BGM 믹스와 덕킹(sidechaincompress), 목소리 정리(highpass·afftdn·acompressor·loudnorm), 라우드니스 측정(ebur128), 컷 시점 찾기(scdet), 프레임 추출, HDR(아이폰 HLG) → SDR 톤매핑(zscale).
- **설치**: Windows `winget install --id Gyan.FFmpeg -e` (또는 `choco install ffmpeg`) / macOS `brew install ffmpeg` / Linux `sudo apt install ffmpeg`
- **확인**: `ffmpeg -version`, `ffprobe -version`
- 참고: 톤매핑에 쓰는 `zscale`은 빌드에 따라 없을 수 있다(`ffmpeg -filters | findstr zscale`). winget/brew 정식 빌드에는 보통 들어 있다.
- winget으로 깔았는데 PATH에 안 잡히면 새 터미널을 열거나 `%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\...\bin`을 확인한다.

## Python 3 + 패키지
- **용도**: `scripts/` 템플릿 — 스토리보드 렌더, 자막 전사 정리, 얼굴 블러, 오디오 정리, 프레임 추출, 누끼.
- **설치**: Windows `winget install Python.Python.3.12` / macOS `brew install python`
- **확인**: `python --version`
- **패키지**: `scripts/requirements.txt` 참고. 가상환경을 권한다(사용자 PC 전역 환경을 건드리지 않기 위해).
  ```
  python -m venv .venv
  .venv\Scripts\activate          (macOS/Linux: source .venv/bin/activate)
  pip install -r scripts/requirements.txt
  ```
- 얼굴 블러·누끼처럼 무거운 패키지(opencv-python, rembg, onnxruntime)는 **별도 venv**로 분리해 두면 다른 작업에 영향을 주지 않는다(예: `.venv-face`).

## 자막 전사: whisper.cpp / faster-whisper
- **용도**: 내레이션 → 문장·단어 타임스탬프 → 자막(captions JSON/srt). 오인식은 사람이 고친다.
- **whisper.cpp** (MIT): GitHub 릴리스에서 OS용 바이너리(`whisper-cli`)를 받고, 모델 파일(ggml, 예: `ggml-small.bin` 수백 MB)을 따로 받는다. NVIDIA GPU가 있으면 CUDA 빌드가 훨씬 빠르다.
  - macOS: `brew install whisper-cpp`
  - Windows: https://github.com/ggml-org/whisper.cpp/releases 에서 zip 받기(설치 프로그램 없음, 압축 해제)
  - 확인: `whisper-cli --help`
  - 팁: 빔 서치(기본값)를 유지한다. 그리디(`-bs 1`)는 빠르지만 단어 반복 오류가 생기기 쉽다.
- **faster-whisper** (MIT, Python): `pip install faster-whisper`. 템플릿 `transcribe.py`는 whisper.cpp 기준이므로 이걸 쓰면 출력 형식을 맞춰야 한다.
- 모델 파일은 저장소·킷에 복사하지 않는다(용량). 사용자가 받은 경로를 인자로 넘긴다.

## Node.js
- **용도**: HyperFrames, Remotion 실행.
- **설치**: Windows `winget install OpenJS.NodeJS.LTS` / macOS `brew install node`
- **확인**: `node --version`, `npx --version`

## HyperFrames (+ GSAP)
- **용도**: HTML + CSS + GSAP 타임라인으로 만드는 영상. 단어별 팝업 자막, 타이포 애니메이션, 인트로/아웃트로 카드, 지도·숫자 카운트 같은 모션그래픽. `check` 명령이 안전 영역·글자 대비·폰트 문제를 자동 검사해서 릴스에 잘 맞는다.
- **라이선스**: Apache 2.0(설치 전 공식 저장소에서 재확인).
- **설치/시작**: `npx hyperframes init <프로젝트이름> --resolution portrait` (전역 설치 불필요, ffmpeg 필요)
- **확인**: `npx hyperframes --version`
- **자주 쓰는 명령**: `npx hyperframes preview`(브라우저 미리보기), `npx hyperframes check`(검사), `npx hyperframes render`(MP4 렌더). 투명 배경(`--format mov` 또는 `webm`)으로 렌더하면 ffmpeg `overlay`로 본편 위에 얹을 수 있다.
- **에이전트 스킬**: `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `gsap` 스킬이 설치돼 있으면 작업 전에 먼저 읽는다(프레임워크 고유 규칙이 있어서 일반 웹 지식만으로 짜면 렌더가 깨진다). 스킬이 없으면 공식 문서(https://hyperframes.heygen.com)의 설치·사용 안내를 따른다.
- 주의: 템플릿이 GSAP를 CDN에서 불러오면 렌더 중 인터넷이 필요하다. 영상 길이는 HTML의 `data-duration`에 고정돼 있으니 자막 JSON 길이에 맞춰 직접 바꾼다.

## Remotion
- **용도**: React 컴포넌트로 만드는 영상. 프레임 번호 기반 계산(`spring`, `interpolate`)이라 정밀한 타이밍 제어에 좋다. React에 익숙하면 선택.
- **라이선스**: 자체 라이선스. 개인·소규모 회사는 무료, 일정 규모 이상 회사는 유료 라이선스가 필요하다. 설치 전에 https://github.com/remotion-dev/remotion/blob/main/LICENSE.md 를 확인하고, 해당되면 결제는 사용자가 판단한다.
- **설치/시작**: 빈 폴더에서 `npm init video` (또는 공식 문서의 템플릿 명령) → `npm install`. 첫 렌더 때 헤드리스 브라우저를 자동으로 내려받는다.
- **확인**: 프로젝트 폴더에서 `npx remotion --version`
- **자주 쓰는 명령**: `npx remotion studio`(미리보기), `npx remotion render <컴포지션ID> out.mp4 --props=captions.json`. 투명 오버레이는 `--codec=prores --prores-profile=4444` 또는 VP9 webm.
- 구조 예: `src/index.jsx`(registerRoot) → `src/Root.jsx`(Composition 목록) → 장면별 컴포넌트 `src/<Scene>.jsx`, 폰트·이미지는 `public/`.

## Python 스크립트 템플릿 (`scripts/`)
| 파일 | 하는 일 |
|---|---|
| `render_storyboard.py` | 스토리보드 JSON → 1080×1920 릴스 mp4 + srt. 컷·크롭·HDR 톤매핑·내레이션/BGM 덕킹·자막 번인(훅 박스 팝, 단어 강조 색)·미리보기/구간 렌더. NVENC 자동 감지 |
| `transcribe.py` | whisper.cpp로 전사 → 문장·단어 타임스탬프 + 32자 이하 captions[] |
| `audio_cleanup.py` | 목소리 정리 체인 + loudnorm(기본 -16 LUFS), 전/후 비교 wav, 효과음 배치 믹스, 라우드니스 측정 |
| `extract_frames.py` | 지정 시각/일정 간격/컷 직후 프레임 추출, 컷 시점 목록(scdet), contact sheet |
| `face_blur.py` | 영상 얼굴 블러(YuNet 검출 + SFace로 기준 인물 식별, 추적, 복원 불가 모자이크). 기준 인물 없으면 전부 블러 |
| `blur_faces_still.py` | 사진 한 장의 얼굴 전부 블러 |
| `cutout.py` | rembg로 배경 제거(누끼) PNG |
| `capcut_pack.py` | (CapCut 쓸 때) 컷별 원본 클립·자막 없는 전체본·srt 묶음 |

- 얼굴 모델(OpenCV Zoo): `face_detection_yunet_2023mar.onnx`(MIT), `face_recognition_sface_2021dec.onnx`(Apache-2.0). https://github.com/opencv/opencv_zoo 에서 받아 `--models-dir`로 넘긴다. InsightFace 계열 사전학습 모델은 비상업 라이선스인 경우가 많아 상업 채널엔 쓰지 않는다.
- 자동 리프레이밍(얼굴 따라 9:16 크롭)은 템플릿에 없다. 필요하면 YuNet 검출 결과로 샷마다 `crop_x`를 정하는 방식으로 확장한다. 기본은 스토리보드의 `crop_x` 수동 지정.

## CapCut (선택)
- **용도**: 손으로 하는 미세 컷·전환·템플릿·효과. 사용자가 원하고 쓸 수 있을 때만.
- **설치**: 공식 사이트 또는 앱 스토어(사용자가 직접 설치·로그인).
- **확인**: 사용자에게 설치·플랜 여부를 묻는다. 에이전트가 앱을 조작하지 않아도 되도록 `capcut_pack.py`로 재료를 묶어 준다.
- 유료 플랜이 있으면 활용하고, 없으면 위 무료 경로로 끝까지 완성한다. 결제·업그레이드는 사용자 본인 판단이며 에이전트는 진행하지 않는다.

## 그 밖에
- **폰트**: 자막용 굵은 산세리프. 오픈 라이선스(SIL OFL 등) 폰트를 프로젝트 `assets/fonts/`에 두고 스토리보드 `settings.font`로 지정한다. 콘텐츠 언어의 문자(한글·악센트 등)를 지원하는지 먼저 확인한다.
- **이모지**: Windows 기본 이모지 폰트에는 국기가 없다. `render_storyboard.py`는 국기를 Twemoji PNG(CC-BY 4.0)로 처음 한 번 내려받아 쓴다 — 출처 표기 권장.
- **효과음·BGM**: 라이선스 확인된 무료 소스만. 저작권 음악은 렌더에 넣지 않고, 인기 음원은 업로드 때 앱에서 사용자가 붙인다.
- **긴 렌더 중 절전 방지**(Windows): 렌더 동안만 `powercfg`나 작은 PowerShell 스크립트(SetThreadExecutionState)로 절전을 막을 수 있다. 끝나면 그 스크립트를 띄운 PID로만 종료한다.
- **GPU 인코딩**: NVIDIA GPU + NVENC 지원 ffmpeg면 `render_storyboard.py`가 자동으로 h264_nvenc를 쓴다. 강제로 CPU 인코딩하려면 `RENDER_X264=1`.
