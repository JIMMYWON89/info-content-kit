# ego lite 설치·연동·확인 절차

출처: ego lite 공식 사이트(https://lite.ego.app/, 다운로드 페이지 https://lite.ego.app/download , 개발사 Citro Labs)와 ego lite가 함께 설치하는 공식 `ego-browser` 스킬의 설치 문서. 버전에 따라 화면이나 명령이 달라질 수 있다. 아래에서 **[공식 문서 확인]**이 붙은 단계는 설치 시점에 공식 사이트의 안내를 다시 확인한다.

## 0. 원칙
- 공식 다운로드처(https://lite.ego.app/ 와 그 사이트가 안내하는 링크)에서만 받는다. 미러·재배포 파일은 쓰지 않는다.
- kit-setup에서는 따로 묻지 않고 진행한다. 다만 OS 설치 창·보안 경고·권한 창, 앱 첫 실행 온보딩은 사용자가 직접 누른다. 에이전트가 이런 창을 대신 클릭하지 않는다.
- 로그인(구글·SNS 등)은 사용자가 브라우저에서 직접 한다. 비밀번호·토큰·인증 코드를 채팅으로 받지 않는다.
- 온보딩에서 다른 브라우저(Chrome 등)의 데이터를 가져올지는 사용자가 고른다. 에이전트가 권하지 않는다.

## 1. 설치돼 있는지 점검
| 셸 | 명령 |
|---|---|
| PowerShell | `Get-Command ego-browser` |
| cmd | `where ego-browser` |
| macOS / Git Bash | `command -v ego-browser` |

명령이 있으면 3번으로 간다. 명령은 있는데 `ego-browser skill`이 "Unknown command"를 내면 예전 버전이다. `ego-browser upgrade`를 실행하고, 그래도 안 되면 다시 설치한다.

## 2. 설치
### Windows
1. 공식 사이트를 연다: `Start-Process https://lite.ego.app/`
2. 사용자가 다운로드 페이지(https://lite.ego.app/download)에서 "Windows (beta)"를 받아 실행한다. Windows판은 베타이고 자동 설치 스크립트는 없다. **[공식 문서 확인]**
3. SmartScreen이 막으면 사용자가 "추가 정보" → "실행"을 누른다. 공식 사이트에서 받은 파일일 때만 그렇게 한다.
4. ego lite가 열리면 사용자가 첫 실행 온보딩을 마친다. 사용자가 "끝났어"라고 할 때까지 기다린다.

### macOS
1. 다운로드 페이지(https://lite.ego.app/download)를 연다(`open https://lite.ego.app/download`). 페이지가 Mac 종류(Apple Silicon / Intel)를 알아서 골라 주고, 두 버전을 나란히 보여 주기도 한다. **[공식 문서 확인]**
2. DMG의 `ego lite.app`을 `/Applications`에 넣는다. 권한이 없으면 `~/Applications`에 넣는다.
3. 첫 실행이 Gatekeeper에 막히면 사용자가 시스템 설정 → 개인정보 보호 및 보안에서 직접 허용한다.
4. 사용자가 앱 첫 실행 온보딩을 마칠 때까지 기다린다.

참고: ego lite를 설치하면 함께 들어오는 공식 `ego-browser` 스킬에 macOS 설치 스크립트(`scripts/install.sh`)가 있다. ego lite를 업그레이드하거나 다시 설치할 때는 그 스크립트를 써도 된다.

### 그 밖의 OS
Linux는 아직 공식 빌드가 없다(공식 FAQ: 로드맵에 있음). 공식 빌드가 없으면 설치하지 않고 5번(대체 경로)으로 간다.

## 3. Claude Code 연동
- 공식 FAQ에 따르면 ego lite를 설치하면 ego-browser와 ego 스킬도 함께 설치된다. 온보딩이 두 가지를 해 준다. `ego-browser` 명령을 PATH에 등록하고, 공식 `ego-browser` 사용 안내 스킬을 Claude Code 스킬 폴더(`~/.claude/skills/ego-browser`)에 연결한다. **[공식 문서 확인]** 버전에 따라 연결 위치가 다를 수 있다.
- 바뀐 PATH는 새로 연 터미널에만 적용된다. 새 터미널이나 새 Claude Code 세션에서 확인한다.
- macOS에서 명령을 못 찾으면 `export PATH="$HOME/.local/bin:$PATH"`를 실행하고 다시 확인한다.
- 스킬 폴더에 연결되지 않았으면 사용자가 ego lite를 다시 열어 온보딩을 마치게 한다. 그래도 없으면 공식 문서를 확인한다.

## 4. 연결 확인
1. 런타임 확인
   - PowerShell/cmd: `ego-browser nodejs -e "console.log('ego-browser ready')"`
   - macOS/Git Bash: `ego-browser nodejs <<'EOF'` 다음 줄에 `console.log('ego-browser ready')`, 그다음 줄에 `EOF`
   - `ego-browser ready`가 출력되면 정상이다.
2. 사용 안내 확인: `ego-browser skill`. 마지막 줄 `[ego-browser:skill] end of guide`까지 출력되면 정상이다. 출력이 잘리면 파일로 저장해 나눠 읽는다.
3. 스킬 확인: Claude Code 스킬 목록에 `ego-browser`가 보이면 연동이 끝난 것이다(공식 안내: 온보딩 후 `/ego-browser`를 입력하고 할 일을 말하면 된다).
4. config.md의 브라우저 항목에 "ego lite 연결됨"을 적는다.

## 5. 실패할 때 (원인을 한 줄로 알리고 대체 경로로)
| 증상 | 원인 | 대응 |
|---|---|---|
| 다운로드 실패 | 네트워크 | 사용자에게 네트워크 확인을 부탁하고 다시 시도. 그래도 안 되면 대체 경로 |
| 설치 파일 실행이 막힘 | SmartScreen 또는 Gatekeeper | 사용자가 보안 창에서 직접 허용 |
| 설치 후에도 명령을 못 찾음 | PATH가 아직 반영되지 않음 | 새 터미널을 열고, 그래도 안 되면 온보딩 다시 진행 |
| 지원하는 빌드가 없음 | OS 미지원 | 대체 경로 |

대체 경로는 WebSearch로 찾고 WebFetch로 원문을 여는 것이다. setup은 멈추지 않고 계속하고, config.md에 "브라우저: WebSearch/WebFetch(ego lite 미설치: <원인>)"라고 적는다.

## 6. 첫 사용 규칙 (모든 스킬·서브에이전트 공통)
- 읽기 전용: 좋아요·팔로우·댓글·DM·게시·결제·설정 변경 금지, 계정정보 입력 금지. 클릭은 페이지 이동과 펼치기까지만 한다.
- SNS 로그인 자동화·쿠키 수집 금지, 크롤러 User-Agent 위장 금지.
- 조사마다 작업 공간을 새로 만들고, 끝나면 반드시 `task.finish()`로 닫는다.
- 브라우저 조작 권한이 사용자에게 넘어간 상태(사용자가 조작 중)면 멈추고 다시 시도하지 않는다.
- 쿠키·캐시·저장소를 지우는 작업은 하지 않는다. 브라우저 프로필 전체에 영향이 갈 수 있다.
