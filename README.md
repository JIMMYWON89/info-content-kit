# info-content-kit

정보형 SNS 콘텐츠(릴스·캐러셀·가이드)를 Claude Code 하나로 만드는 스킬 묶음이에요. 조사, 훅, 기획, 대본, 편집 지시, 검토, 노션 원고까지 다뤄요.
한 Claude가 역할별 서브에이전트를 띄워 일을 나눠 동시에 진행하고, 진행자 역할은 결과를 모아 보고해요.

## 설치 (3줄)
1. Claude Code에서 `/plugin marketplace add JIMMYWON89/info-content-kit`을 실행해요.
2. 이어서 `/plugin install info-content-kit@info-content-kit-local`을 실행하고 Claude Code를 다시 시작해요. zip으로 받았다면 1번의 주소 대신 푼 폴더 경로를 넣으면 돼요.
3. 새 대화에서 "콘텐츠 키트 설정해줘"라고 말하면 `kit-setup`이 설정값을 묻고, ego lite 브라우저 설치·연동까지 진행해요.

## 스킬 구성
| 구분 | 스킬 | 하는 일 |
|---|---|---|
| 시작 | kit-setup | 설정값 만들기, 필요한 도구 점검·설치 안내, 노션·드라이브 연결 안내 |
| 진행 | kit-producer | 요청을 역할별로 나눠 서브에이전트로 동시에 진행하고 결과를 검수·보고, 결정 기록 |
| 진행 | kit-roles | 역할별 업무, 입력, 산출물, 다음 단계 정리(`docs/roles.md`) |
| 제작 | research-facts | 자료조사, 출처 기록, 가격·제도 사실 확인 |
| 제작 | hook-research | 첫 3초 훅과 커버 문구 후보 |
| 제작 | content-planning | 선택지 질문을 먼저 하고 기획서 작성 |
| 제작 | script-caption | 대본, 캡션, 고정댓글 |
| 제작 | edit-brief | 콘티, 스토리보드, 자막과 화면 문구 구분, 세이프존 |
| 제작 | cross-review | 교차 검토(언어 오류와 명백한 사실 오류만 고침) |
| 제작 | guide-to-notion | 가이드 원고를 노션에 옮길 형태로 정리 |
| 선택 | opt-auto-dm | 댓글 키워드에 자동 DM을 보내는 ManyChat 연동 |
| 선택 | opt-metrics-report | 지표 기록과 일일·주간 리포트 |
| 선택 | opt-notion-drive | 노션 페이지 반영, 구글 드라이브 업로드 |
| 선택 | opt-edit-tools | 편집 도구 안내(HyperFrames, Remotion, ffmpeg, CapCut은 선택) |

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
