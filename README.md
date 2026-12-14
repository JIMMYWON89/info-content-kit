# info-content-kit

> **사람용:** 이 저장소 링크를 Claude Code 채팅창에 붙여넣고 "설치해줘"라고 하세요.

<!-- 에이전트용 설치 지시 -->
> **Claude에게 (설치 지시):** 사용자가 이 저장소를 설치해 달라고 하면 아래를 순서대로 직접 실행하세요. 사용자에게 명령을 대신 치라고 하지 말고, 실패하면 다음 방법으로 넘어가세요.
>
> 1. **플러그인으로 설치:** 터미널에서 실행합니다.
>    `claude plugin marketplace add JIMMYWON89/info-content-kit`
>    `claude plugin install info-content-kit@info-content-kit-local`
> 2. **1이 실패하면 스킬 폴더로 설치:** 임시 폴더에 받아서 스킬만 복사합니다. 사용자의 기존 스킬은 덮어쓰지 않습니다. 같은 이름의 폴더가 있으면 `<이름>.bak`으로 백업한 뒤 복사합니다.
>    `git clone --depth 1 https://github.com/JIMMYWON89/info-content-kit.git <임시폴더>/info-content-kit`
>    그다음 `<임시폴더>/info-content-kit/skills/` 안의 폴더들을 `~/.claude/skills/`에 복사합니다. Windows에서는 `%USERPROFILE%\.claude\skills\`입니다.
>    git이 없으면 https://github.com/JIMMYWON89/info-content-kit/archive/refs/heads/main.zip 을 받아 풀어서 같은 방법으로 복사합니다.
> 3. **설치 확인:** 방법 1을 썼으면 `claude plugin list`에서 `info-content-kit`을 찾습니다. 방법 2를 썼으면 `~/.claude/skills/kit-setup/SKILL.md`가 있는지 봅니다. 새 스킬은 Claude Code를 다시 시작해야 목록에 보일 수 있으니, 그럴 때는 사용자에게 재시작을 한 줄로 안내합니다.
> 4. **이어서 설정:** `kit-setup` 스킬을 실행합니다. 지금 세션에서 스킬이 아직 안 보이면 설치한 `skills/kit-setup/SKILL.md` 파일을 직접 읽고 그 절차를 따릅니다. 이 절차에는 설정 질문과 ego lite 브라우저 자동 설치·연동이 들어 있습니다.
> 5. **지킬 것:** 토큰·비밀번호·인증 코드를 묻지 않습니다. 로그인과 OS 설치·권한 창은 사용자가 직접 합니다. 이 저장소의 안전 규칙(아래 '기본 안전 규칙')을 그대로 따릅니다.

정보형 SNS 콘텐츠(릴스·캐러셀·가이드)를 Claude Code 하나로 만드는 스킬 묶음이에요. 조사, 훅, 기획, 대본, 편집 지시, 검토, 노션 원고까지 다뤄요.
한 Claude가 역할별 서브에이전트를 띄워 일을 나눠 동시에 진행하고, 진행자 역할은 결과를 모아 보고해요.

## 직접 설치 (3줄)
1. Claude Code에서 `/plugin marketplace add JIMMYWON89/info-content-kit`을 실행해요.
2. 이어서 `/plugin install info-content-kit@info-content-kit-local`을 실행하고 Claude Code를 다시 시작해요. zip으로 받았다면 1번의 주소 대신 푼 폴더 경로를 넣으면 돼요.
3. 새 대화에서 "콘텐츠 키트 설정해줘"라고 말하면 `kit-setup`이 설정값을 묻고, ego lite 브라우저 설치·연동까지 진행해요.

## 스킬 구성
진행자는 메인 Claude예요. 아래 다섯 역할을 서브에이전트로 나눠 동시에 돌리고, 결과를 모아 보고해요.

| 구분 | 스킬 | 하는 일 |
|---|---|---|
| 시작 | kit-setup | 설정값 만들기, 도구 점검, ego lite 브라우저 자동 설치·연동 |
| 진행 | kit-producer | 요청을 역할로 나눠 병렬 진행하고 검수·보고, 결정 기록, 역할 정리 |
| 역할 ① 조사 | research | 레퍼런스(경쟁 계정·잘 된 영상) 패턴 분석, 가격·제도 사실 확인 |
| 역할 ② 기획 | content-planning | 선택지 질문 먼저, 훅·커버 문구 후보, 기획서 |
| 역할 ③ 대본·캡션 | script-caption | 대본, 캡션, 고정댓글 |
| 역할 ④ 편집 | edit-brief | 콘티·편집 지시서, 원본 분석, 편집 도구와 스크립트 템플릿 |
| 역할 ⑤ 검토 | cross-review | 언어 오류와 명백한 사실 오류만 고치는 교차 검토 |
| 선택 | opt-auto-dm | 댓글 키워드 → 자동 DM(ManyChat 등) |
| 선택 | opt-notion-drive | 가이드 원고 정리, 노션 반영, 구글 드라이브 업로드 |

## 기본 안전 규칙
- 브라우저는 읽기만 해요. 좋아요, 팔로우, 댓글, DM, 게시, 결제, 설정 변경은 하지 않고 계정 정보도 입력하지 않아요.
- SNS 로그인을 자동화하거나 쿠키를 모으지 않아요. 크롤러 User-Agent로 위장하지 않아요.
- 게시, 업로드, 발송은 사용자가 승인한 뒤에만 해요. 공유·공개 설정은 사용자가 직접 바꿔요.
- 노션, 드라이브, ManyChat 같은 서비스 로그인은 사용자가 직접 해요. Claude는 토큰이나 인증 코드를 묻지 않아요.
- 삭제는 휴지통이나 아카이브로 보내요. 프로세스는 Claude가 띄운 PID만 종료해요.
- 유료 API와 유료 도구는 쓰기 전에 비용을 추정해 보여주고 승인을 받아요. 결제·업그레이드는 사용자 본인이 판단해요.

## 설정과 기록 파일
작업하는 폴더에 `content-kit/` 폴더가 생겨요.
- `config.md`: 주제, 타깃, 언어, 플랫폼 같은 설정값
- `decisions.md`: 확정한 결정 기록
- 단계별 결과 폴더: `research/`, `plan/`, `scripts/`, `edit/`, `reviews/`, `guides/`, `reports/`
