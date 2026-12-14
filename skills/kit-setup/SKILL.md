---
name: kit-setup
description: info-content-kit 첫 실행 설정과 도구 점검·설치 안내. 채널 주제·타깃·언어·플랫폼·톤 등을 질문해 content-kit/config.md, content-kit/decisions.md, 산출물 폴더를 만들고, 브라우저 조사 도구·Python·ffmpeg·Node·노션·구글 드라이브 연결 상태를 점검한다. "콘텐츠 킷 설정", "처음 설정", "초기 설정", "셋업", "config 만들어", "도구 설치", "노션 연결", "드라이브 연결", "ffmpeg 설치", "kit setup", "setup", "onboarding", "configure content kit" 같은 말이 나오거나, 다른 kit 스킬이 content-kit/config.md가 없다고 알릴 때 반드시 이 스킬을 먼저 쓴다.
---

# kit-setup — 첫 실행 설정 + 도구 연동 안내

## 언제 쓰나
- 프로젝트에 `content-kit/config.md`가 없을 때(다른 kit 스킬은 이 파일이 없으면 여기로 보낸다).
- 사용자가 설정값(주제·타깃·플랫폼 등)을 바꾸고 싶을 때.
- 새 도구(브라우저, ffmpeg, 노션, 드라이브)를 연결·점검하고 싶을 때.

모든 kit 스킬이 같은 설정을 읽어야 결과가 일관된다. 그래서 설정은 한 파일에 모으고, 한 번 정한 값은 다시 묻지 않는다.

## 입력
- 사용자 답변(아래 질문).
- 이미 `content-kit/config.md`가 있으면 그 내용(바꿀 항목만 다시 묻는다).

## 단계

### 1. 기존 설정 확인
프로젝트 루트에서 `content-kit/config.md`를 찾는다. 있으면 현재 값을 표로 보여 주고 "바꿀 항목만 알려 주세요"라고 묻는다. 없으면 2단계로.

### 2. 설정 질문 (한 번에 묶어서)
질문을 하나씩 던지면 사용자가 지친다. 아래를 한 메시지에 번호 목록으로 보내고, 각 항목에 예시와 ★추천 기본값을 붙인다. 모르는 항목은 "기본값으로"라고 답해도 되게 한다.

1. 채널 이름(선택) — 예: "소도시 여행 노트"
2. 주제 — 예: 일본 소도시 여행 팁, 자취 요리, 재테크 기초
3. 타깃 — 나라·연령·관심사. 예: 한국 20대, 가성비 여행에 관심
4. 콘텐츠 언어 — 영상·캡션에 쓸 언어
5. 사용자 모국어 — 콘텐츠 언어와 다르면 모든 외국어 문장 옆에 모국어 뜻을 병기한다
6. 플랫폼 — Instagram 릴스/캐러셀, TikTok, YouTube Shorts 등(복수 선택). ★IG+TikTok 겸용이면 세이프존 규칙 자동 적용
7. 톤/화자 설정 — 예: 자신감 있는 현지 전문가 조언 톤 / 친구 같은 말투, 얼굴 노출 여부, 내레이션 방식(본인 녹음·자막만)
8. 업로드 주기 — 예: 주 3회
9. 화폐·단위 표기 — 예: 원화(₩)+현지 화폐 병기, km
10. 사용 가능한 도구 — 브라우저 자동화, 노션, 구글 드라이브, 편집 도구(ffmpeg·CapCut 등) — 3단계 점검 결과로 채워도 된다
11. 결정 기록 파일 경로 — ★기본 `content-kit/decisions.md`

### 3. 도구 점검
설치 여부를 확인만 하는 명령은 바로 실행해도 된다. 설치 명령은 무엇을 왜 설치하는지와 명령을 먼저 보여 주고, 사용자가 승인한 뒤에만 실행한다(사용자 PC에 흔적이 남기 때문). 예외: ego lite는 아래 절차대로 따로 묻지 않고 진행한다(OS 설치 창은 어차피 사용자가 누른다).

| 도구 | 언제 필요 | 점검 | 없을 때 |
|---|---|---|---|
| 브라우저 조사 도구(ego lite) | 리서치·훅 레퍼런스 | `ego-browser --version` (+ 아래 연결 확인) | 아래 'ego lite 자동 설치·연동'을 바로 진행. 실패하면 WebSearch/WebFetch로 대체 |
| Python 3 | 자막·지표 정리 스크립트 | `python --version` 또는 `python3 --version` | OS별 설치 안내(Windows: `winget install Python.Python.3.12`, macOS: `brew install python`) |
| ffmpeg | 편집(컷·자막·렌더)을 직접 할 때만 | `ffmpeg -version` | Windows: `winget install --id Gyan.FFmpeg -e`, macOS: `brew install ffmpeg`, Linux: 패키지 매니저 |
| Node.js | 모션그래픽 도구(Remotion·HyperFrames 등)를 쓸 때만 | `node --version` | Windows: `winget install OpenJS.NodeJS.LTS`, macOS: `brew install node` |
| 노션 | 가이드 원고 반영(opt-notion-drive) | 노션 도구가 보이는지 확인 | 아래 '연결 안내' |
| 구글 드라이브 | 결과물 공유(opt-notion-drive) | 드라이브 도구가 보이는지 확인 | 아래 '연결 안내' |

편집을 안 하는 사용자에게 ffmpeg·Node 설치를 권하지 않는다. 필요한 순간에 edit-brief가 다시 안내한다.

#### ego lite 자동 설치·연동 (따로 묻지 않고 진행)
ego lite는 에이전트가 쓸 수 있는 Chromium 기반 브라우저다. 정부·기관 공식 사이트 일부는 단순 fetch를 막거나 표·가격표가 스크립트로 그려져서, 리서치 품질이 크게 올라간다. 그래서 kit-setup에서는 별도 확인 질문 없이 설치 → 연동 → 연결 확인까지 이어서 진행한다. 단, OS의 설치 창·권한 창(SmartScreen, macOS 보안 허용 등)과 앱 첫 실행 온보딩은 사용자가 직접 누르고, 로그인도 사용자가 직접 한다. 자세한 절차와 문제 해결은 `references/ego-lite.md`를 읽고 그대로 따른다.

요약:
1. 점검: `ego-browser --version`. 있으면 3으로.
2. 설치(공식 다운로드처 https://lite.ego.app/ 만 사용):
   - Windows(베타): 다운로드 페이지를 열어(`Start-Process https://lite.ego.app/download`) 사용자가 "Windows (beta)" 설치 파일을 받아 실행하게 하고, 설치·온보딩이 끝났다는 말을 기다린다.
   - macOS: `open https://lite.ego.app/download`로 다운로드 페이지를 열고(Mac 종류 자동 선택), 받은 앱을 `/Applications`에 설치한다. 다른 곳에서 받은 파일은 쓰지 않는다.
   - Linux 등: 아직 공식 빌드가 없으므로 대체 경로로 간다.
3. 연동: 앱 첫 실행 온보딩이 `ego-browser` 명령을 PATH에 등록하고, Claude Code 스킬 폴더(`~/.claude/skills/ego-browser`)에 사용 안내 스킬을 연결한다. 새 터미널에서 확인한다.
4. 연결 확인: `ego-browser nodejs -e "console.log('ego-browser ready')"` → `ego-browser ready` 출력, `ego-browser skill` → 사용 안내 출력. 스킬 목록에 ego-browser가 보이면 끝.
5. 실패하면 원인(다운로드 실패·보안 차단·PATH 미반영·지원 안 되는 OS)을 한 줄로 알리고, WebSearch/WebFetch로 대체해 setup을 계속한다. config.md의 브라우저 항목에 결과를 적는다.

첫 사용 규칙: 읽기 전용(좋아요·팔로우·댓글·DM·게시·결제·설정 변경 금지, 계정정보 입력 금지), 작업이 끝나면 `task.finish()`로 작업 공간을 닫는다. 로그인이 필요한 사이트는 사용자가 브라우저에서 직접 로그인한다.

#### 노션·구글 드라이브 연결 안내 (안내만)
- claude.ai 사용자는 claude.ai 설정의 커넥터(Connectors) 화면에서 Notion / Google Drive를 직접 연결한다.
- Claude Code에서는 `/mcp` 명령으로 서버 목록을 열고 해당 서버의 로그인을 사용자가 직접 진행한다.
- 토큰·인증 코드·비밀번호·콜백 URL을 채팅으로 달라고 하지 않는다. 연결은 사용자가 끝내고 "연결했어"라고 알려 주면 도구 목록으로 다시 확인한다.
- 공유·공개 범위 설정도 사용자가 직접 한다.

### 4. 파일·폴더 만들기
아래를 만든다. 이미 있으면 덮어쓰기 전에 `.bak` 백업을 남긴다.

```
content-kit/
  config.md
  decisions.md
  research/  plan/  scripts/  edit/  reviews/  guides/  reports/
```

`content-kit/config.md` 형식:

```markdown
# content-kit 설정
- 채널 이름:
- 주제:
- 타깃(나라·연령·관심사):
- 콘텐츠 언어:
- 사용자 모국어(번역 병기):
- 플랫폼:
- 톤/화자:
- 업로드 주기:
- 화폐·단위:
- 사용 가능한 도구: 브라우저= / 노션= / 드라이브= / 편집= 
- 결정 기록: content-kit/decisions.md
- 산출물 폴더: content-kit/research, plan, scripts, edit, reviews, guides, reports
- 세이프존: (IG+TikTok 겸용이면) 1080x1920 기준 텍스트 x60–930, y150–1440
```

`content-kit/decisions.md` 형식(최신이 위):

```markdown
# 결정 기록
확정된 결정은 바로 여기 적고 다시 묻지 않는다.

| 날짜 | 주제 | 결정 | 근거/메모 |
|---|---|---|---|
```

빈 폴더가 사라지지 않도록 필요하면 각 폴더에 `.gitkeep`을 둔다.

### 5. 마무리 보고
- 만든 파일 경로, 설정 요약 표, 도구 상태(있음/없음/대체), 사용자가 직접 해야 할 일(예: 노션 연결)을 짧게 보고한다.
- 다음 단계로 kit-producer를 안내한다: "만들고 싶은 콘텐츠를 말해 주면 진행합니다."

## 산출물
- `content-kit/config.md`, `content-kit/decisions.md`
- `content-kit/research/`, `plan/`, `scripts/`, `edit/`, `reviews/`, `guides/`, `reports/`

## 다음 스킬
- kit-producer(콘텐츠 제작 전체 진행)
- 역할 구조가 궁금하면 kit-producer(references/roles.md)

## 보안 규칙 요약 (서브에이전트에도 그대로 전달)
- 브라우저는 읽기 전용: 좋아요·팔로우·댓글·DM·게시·결제·설정 변경 금지, 계정정보 입력 금지. 브라우저 자동화를 썼으면 작업 공간을 닫는다(예: ego lite는 task.finish).
- SNS 로그인 자동화·쿠키 수집 금지. 쿠키·비밀번호 파일을 다루지 않는다. 크롤러/봇 User-Agent 위장 금지.
- 외부 게시·업로드·발송은 사용자 승인 후에만. 공유·공개 범위 설정은 사용자가 직접.
- 삭제는 휴지통/아카이브로, 덮어쓰기 전 백업. 프로세스 종료는 내가 띄운 PID로만.
- 유료 API·유료 수집 도구는 비용 추정을 보여 주고 승인받은 뒤 실행. 결제·업그레이드 버튼은 누르지 않는다.
- 로그인·연결은 사용자가 직접. 토큰·인증 코드·비밀번호를 채팅으로 요구하지 않는다.
- 댓글 작성자 등 개인정보는 최소 저장, 외부 전송 금지.
