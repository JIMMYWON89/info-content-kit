---
name: kit-roles
description: info-content-kit의 역할별 업무 정리(기획, 리서치, 훅리서치, 가이드/자료공유, 영상분석, 운영, 분석, 자동 DM 관리, 영상편집, 모션그래픽 편집, 교차검토)와 '역할 = 서브에이전트 + 스킬' 매핑을 안내한다. 누가 무엇을 하는지, 어느 스킬을 언제 서브에이전트로 띄우는지, 역할 사이 입력·산출물이 어떻게 이어지는지 알고 싶을 때 쓴다. "역할 정리", "역할별 업무", "누가 뭐 해", "어떤 스킬 써", "서브에이전트 언제", "분업 구조", "역할 표", "who does what", "roles", "role map", "which skill", "team structure" 같은 말이 나오거나, 총괄이 작업을 어느 역할에 맡길지 헷갈릴 때 쓴다.
---

# kit-roles — 역할별 업무 정리

## 언제 쓰나
- 사용자가 킷의 분업 구조를 묻거나, 어떤 스킬을 언제 쓰는지 알고 싶을 때.
- 총괄(kit-producer)이 일을 나누다가 담당 역할·산출물 경로가 헷갈릴 때.
- 서브에이전트 지시문을 쓰기 전에 그 역할의 입력·산출물·다음 단계를 확인할 때.

자세한 표는 `docs/roles.md`(플러그인 폴더 기준)에 있다. 역할 하나만 확인하면 아래 요약으로 충분하고, 전체 흐름이나 매핑 표가 필요하면 그 문서를 읽는다.

## 핵심 개념
사용자는 Claude 하나만 쓴다. 그래서 **역할 = 서브에이전트(Agent 도구) + 스킬**이다. 메인 대화가 총괄이 되고, 역할마다 서브에이전트를 띄우며 해당 스킬 절차를 따르라고 지시한다. 서로 결과를 기다리지 않는 역할은 한 메시지에서 동시에 띄운다. 그래야 사용자 대기 시간이 줄어든다.

## 역할 요약

| 역할 | 스킬 | 산출물 | 언제 띄우나 |
|---|---|---|---|
| 총괄 | kit-producer | decisions.md, 보고 | 메인 대화 자체 |
| 리서치 | research-facts | `content-kit/research/<주제>.md` | 요청 직후(훅리서치와 동시) |
| 훅리서치 | hook-research | `content-kit/research/<주제>_hooks.md` | 요청 직후(리서치와 동시) |
| 기획 | content-planning | `content-kit/plan/<주제>.md` | 질문 답을 받은 뒤 |
| 대본·캡션 | script-caption | `content-kit/scripts/<주제>.md` | 기획 확정 후 |
| 가이드/자료공유 | guide-to-notion | `content-kit/guides/<주제>.md` | 가이드형, 대본·사실 확정 후 |
| 영상분석 | opt-edit-tools | `content-kit/edit/inventory.md` | 원본이 있으면 요청 직후 |
| 영상편집(컷·오디오·자막·렌더) | edit-brief → opt-edit-tools | `content-kit/edit/out/` | 편집 지시서 확정 후 |
| 편집(모션그래픽) | edit-brief → opt-edit-tools | `content-kit/edit/<주제>_motion/` | 영상편집과 동시 |
| 교차검토 | cross-review | `content-kit/reviews/<주제>.md` | 사용자가 고른 뒤, 편집 지시와 동시 |
| 운영 | opt-auto-dm, opt-metrics-report | `content-kit/reports/` | 첫 게시 전, 이후 필요 시 |
| 자동 DM 관리 | opt-auto-dm | `content-kit/reports/dm_flows.md` | DM 유도 게시물이 잡히면 |
| 분석(지표 리포트) | opt-metrics-report | `content-kit/reports/<날짜>_metrics.md` | 게시 후 지표 파일을 받으면 |

## 단계
1. `content-kit/config.md`를 읽는다. 없으면 kit-setup을 먼저 안내한다.
2. 질문에 맞는 역할을 위 표에서 찾아 답한다.
3. 입력·다음 단계 연결, 전체 흐름도, 공통 원칙이 필요하면 `docs/roles.md`를 읽고 해당 절을 인용한다.
4. 실제 작업을 시작하려는 요청이면 kit-producer로 넘긴다.

## 입력 / 산출물
- 입력: 사용자 질문, `content-kit/config.md`.
- 산출물: 채팅 답변(파일을 새로 만들지 않는다).

## 다음 스킬
- 작업 진행: kit-producer
- 설정 변경: kit-setup

## 보안 규칙 요약 (서브에이전트에도 그대로 전달)
- 브라우저는 읽기 전용: 좋아요·팔로우·댓글·DM·게시·결제·설정 변경 금지, 계정정보 입력 금지. 브라우저 자동화를 썼으면 작업 공간을 닫는다.
- SNS 로그인 자동화·쿠키 수집 금지, 쿠키·비밀번호 파일 다루지 않기. 크롤러/봇 User-Agent 위장 금지.
- 외부 게시·업로드·발송은 사용자 승인 후에만. 공유 설정은 사용자가 직접.
- 삭제는 휴지통/아카이브로, 덮어쓰기 전 백업. 프로세스 종료는 내가 띄운 PID로만.
- 유료 도구는 비용 추정을 보여 주고 승인 후 실행. 결제 버튼 금지.
- 로그인·연결은 사용자가 직접. 토큰·인증 코드·비밀번호 요구 금지.
- 개인정보는 최소 저장, 외부 전송 금지.
