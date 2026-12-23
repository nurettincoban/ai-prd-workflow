<div align="center">

<a href="https://nurettincoban.github.io/ai-prd-workflow/"><img src=".github/social-preview.png" width="820" alt="AI PRD Workflow: 에이전트가 만들기 전에 무엇을 만들지 먼저 정하세요"></a>

# 📋 AI PRD Workflow

**아이디어 또는 기존 코드 → 검증된 PRD → 기능 → 규칙 → 순서가 정해진 RFC → 리뷰와 테스트를 거친 코드**

[![CI](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml/badge.svg)](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/nurettincoban/ai-prd-workflow?style=flat&color=orange)](https://github.com/nurettincoban/ai-prd-workflow/stargazers)
[![Claude Code](https://img.shields.io/badge/Claude_Code-plugin-d97757)](#빠른-시작)
[![Agent Skills](https://img.shields.io/badge/Agent_Skills-Codex%20%C2%B7%20Copilot%20%C2%B7%20Cursor%20%C2%B7%20Gemini%20%C2%B7%20OpenCode%20%C2%B7%20Devin-555555)](#설치-옵션)

**[🌐 웹사이트](https://nurettincoban.github.io/ai-prd-workflow/)** · **[실제 실행 보기](#한-번의-실행이-만들어-낸-것)** · **[빠른 시작](#빠른-시작)** · **[작동 방식](#작동-방식)** · **[왜](#왜-이-워크플로인가)** · **[근거](#근거)** · **[설치 옵션](#설치-옵션)**

[English](README.md) · [简体中文](README.zh-CN.md) · [Türkçe](README.tr.md) · [日本語](README.ja.md) · 한국어 · [Español](README.es.md)

</div>

> [!NOTE]
> 이 번역은 영어 README보다 늦게 갱신될 수 있습니다. 내용이 다르면 [영어판](README.md)을 기준으로 합니다.

---

AI 코딩 에이전트는 코드를 잘 작성합니다. 하지만 무엇을 만들지 정하고, 어제 내린 결정을 기억하고, 두 문서가 서로 어긋난다는 사실을 알아차리는 데는 서툽니다. 이 워크플로는 바로 그 부분을 맡습니다. 아이디어(또는 이미 존재하는 코드베이스)를 리뷰를 거친 제품 명세(PRD), 우선순위가 매겨진 기능, 프로젝트 규칙, 그리고 의존 관계 순서로 정렬된 작은 구현 명세(RFC)로 바꾼 다음, 하나씩 구현하고 리뷰합니다.

모든 단계는 다음 단계가 읽을 markdown 파일을 남기므로, 채팅 세션이 끝나도 결정이 사라지지 않습니다. 또한 스크립트가 파일들이 여전히 서로 일치하는지 확인합니다. 배워야 할 CLI도, 도입해야 할 프레임워크도, 특정 도구에 대한 종속도 없습니다. 명령어는 평범한 프롬프트이고, Claude Code, Codex, Copilot, Cursor, Gemini CLI, OpenCode, Devin용 스킬로 설치됩니다.

## 코드가 만들어진 뒤 명세가 바뀌면

누군가 PRD의 한 줄을 고칩니다. 이미 끝난 작업을 다시 완료로 표시하는 것이 전에는 괜찮았지만 이제는 오류입니다. 아무것도 깨지지 않습니다. 모든 ID는 여전히 유효하고, 테스트도 통과하고, 코드는 이제 명세와 정반대로 동작합니다. 다음 에이전트는 먼저 연 파일을 믿습니다.

프롬프트로는 해결할 수 없는 부분이라 스크립트가 맡습니다. `trace-check.py`는 각 문서가 어떤 문구를 근거로 작성되었는지를 `trace-lock.json`에 기록합니다(이 파일은 커밋합니다). 문구가 바뀌면, 이전 문구 위에 만들어진 것은 누군가 다시 읽을 때까지 검사에 실패합니다.

```
FAIL  FR-3 was reworded after CLI-3, F8 were written against it -- reread, fix what no longer holds, then --accept CLI-3:FR-3 F8:FR-3
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
        built on those: CODE-003, RFC-003, TESTS-003
```

`CODE-003`은 RFC-003으로 작성된 코드입니다. 테스트에 그 테스트가 증명하는 기준을 태그(`RFC-003#7`)로 달아 두면, 기준이 바뀌었을 때 다시 봐야 할 테스트도 알려 줍니다. 완성된 예제로 시험해 보세요. Python만 있으면 되고 모델도 API 키도 필요 없습니다.

```bash
git clone https://github.com/nurettincoban/ai-prd-workflow.git
cp -r ai-prd-workflow/examples/todo-cli td && cd td
python3 ../ai-prd-workflow/scripts/trace-check.py . --accept    # 프로젝트의 현재 상태를 기록
sed -i.bak 's/It is not an error to mark/It is an error to mark/' PRD.md
python3 ../ai-prd-workflow/scripts/trace-check.py .             # 변경이 어디까지 닿는지 확인
```

두 번째 실행은 우리가 심어 두지 않은 문제도 보고합니다. 이 예제의 테스트 계획이 빠뜨린 RFC-006의 기준 하나입니다.

- **에이전트에서:** 명령어가 검사를 실행하고 작성한 내용을 기록하며, 변경은 다시 읽은 뒤에만 수락하도록 지시받습니다. `--impact FR-3`은 요구사항을 바꾸기 *전에* 그것에 의존하는 모든 것을 나열하고, `/manage-changes`는 이 목록에서 시작합니다.
- **CI에서:** 명세만 바꾸고 나머지를 잊은 pull request를 한 단계로 실패시킵니다.

```yaml
# .github/workflows/spec.yml
on: pull_request
jobs:
  spec:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: nurettincoban/ai-prd-workflow@main   # 또는 커밋으로 고정
```

이 아이디어는 안전이 중요한 소프트웨어의 요구사항 도구에서 빌려 온 것으로, 거기서는 *suspect link*라고 부릅니다([Doorstop](https://doorstop.readthedocs.io/en/v3.1/cli/validation.html)에 있습니다). 스크립트는 문구가 바뀌었다는 것만 알 뿐, 그 변경이 중요한지는 모릅니다. 그 판단은 여전히 여러분이나 에이전트의 몫입니다.

## 한 번의 실행이 만들어 낸 것

우리 자신의 v2.0 프롬프트가 만들어 낸 작은 URL 단축 서비스의 명세를 가져왔습니다. 완성된 것처럼 보입니다. 여기에 그 명령어를 실행했고, 코드가 존재하기도 전에 잡아낸 것 중 세 가지는 다음과 같습니다:

| 있던 내용 | 워크플로가 한 일 |
|---|---|
| "짧은 URL을 HTTP 301로 원래 URL에 리디렉션한다" | `/verify-prd`: 브라우저는 301을 캐시하므로, 반복 클릭은 절대 집계되지 않고 삭제된 링크도 계속 리디렉션된다. 수정된 명세는 302로 리디렉션하며, [RFC-003](examples/url-shortener/after/RFCs/RFC-003-Redirect-and-Click-Recording.md)은 "절대 301이 아님"을 테스트한다. |
| 사용자 계정이 없는데, 누구나 "짧은 URL을 삭제"할 수 있다 | `/verify-prd`: 누구나 다른 사람의 링크를 삭제할 수 있다. 결정할 사람이 없었기 때문에, 제안한 수정안을 결정이 아니라 **(assumption)**(가정)으로 표시한 미해결 질문으로 적었다. |
| [RFC-002](examples/url-shortener/before/RFCs/RFC-002-Click-Analytics.md)는 기능 F5, F6, F11을 담당한다고 주장한다 | `/workflow-status`: 그 인수 기준은 API만 테스트하므로, 이 기능들이 요구하는 분석 페이지와 차트를 누군가 만들게 할 장치가 없었다. 모든 ID가 인용되어 있었기 때문에 스크립트로는 알아낼 수 없었다. |

우리가 직접 정리한 문제 **10개 중 10개**를 `/verify-prd`가 그 목록을 보지 않고 찾아냈습니다. (일반 에이전트에게 같은 PRD를 리뷰하게 해도 찾아냈습니다: [평가 결과](evals/README.md#results).) 문서 간 문제는 **13개 중 11개**를 현재의 `/workflow-status`가 세 번의 실행 모두에서 찾아냈고, 채점은 블라인드로 했습니다. 3.1.0 프롬프트는 8개, 9개, 8개를 찾았고, 새 검사는 같은 계획에서 그 프롬프트가 놓친 것을 기준으로 작성했으므로 [이를 보류된 점수가 아니라 회귀 검사로 읽어 주세요](examples/url-shortener/workflow-status-reruns/GRADING.md). **12개의 RFC**와 **203개의 계획된 테스트**는 3.1.0 명령어로 생성되었고, 각 RFC는 두 번째 모델이 사전 맥락 없이 읽었습니다(콜드 리드). 이 리더들은 직접 시작했습니다. Claude Opus 5.5에서 에이전트 시간 약 1시간이 걸렸고, 명령어의 질문에 답한 사람은 없었습니다. **[전체 실행 둘러보기 →](examples/url-shortener/)**

## 빠른 시작

Claude Code에서 플러그인을 설치합니다:

```
/plugin marketplace add nurettincoban/ai-prd-workflow
/plugin install prd-workflow@ai-prd-workflow
```

> [!IMPORTANT]
> 지금 Claude Code를 재시작하세요. 실행 중인 세션은 새 스킬을 인식하지 못해서 첫 명령이 `Unknown skill`로 실패합니다. 설치가 잘못된 것처럼 보이지만, 세션이 오래되었을 뿐입니다.

그다음 인터뷰를 시작합니다. 약 10분이 걸리고, 몇 분만 더 지나면 `/verify-prd`가 이 워크플로가 맞는지 알려 줍니다:

```
/prd-workflow:create-prd
/prd-workflow:verify-prd
```

<details>
<summary><b>Codex, GitHub Copilot, Cursor, Gemini CLI, OpenCode, Devin 또는 모든 채팅 어시스턴트</b></summary>

스킬을 프로젝트에 설치합니다:

```bash
cd your-project
curl -fsSL https://raw.githubusercontent.com/nurettincoban/ai-prd-workflow/main/install.sh | bash -s -- .
```

같은 이유로 설치한 뒤에는 도구를 재시작하세요. Codex에서는 `/create-prd` 대신 `$create-prd`를 입력합니다. 채팅 어시스턴트(ChatGPT, Claude.ai 등)에서는 [명령어 표](#작동-방식)에서 프롬프트를 복사해 붙여넣으세요.

</details>

전체 순서이며, `install.sh`가 명령어에 붙여 주는 짧은 이름으로 표시했습니다. 플러그인에서는 각 명령어에 접두사가 붙습니다: `/prd-workflow:extract-features`.

```
/create-prd          # 인터뷰 → PRD.md   (기존 코드가 있다면 대신 /document-existing)
/verify-prd          # 빠진 부분과 모순 → 개선된 PRD.md + PRD-REVIEW.md
/extract-features    # → FEATURES.md
/generate-rules      # → RULES.md
/generate-rfcs       # → RFCs/ + RFCS.md, 의존 관계 순서대로
/test-strategy       # → TEST-STRATEGY.md, 테스트를 작성하기 전에
/implement-rfc 001   # 계획 → 사용자 승인 → 코드 → 동작한다는 증거
/review-rfc 001      # 새 컨텍스트에서 리뷰 → reviews/REVIEW-RFC-001.md
```

다음에 무엇을 해야 할지 모르겠다면 `/workflow-status`를, 요구사항이 바뀌면 `/manage-changes`를 실행하세요.

**모든 프로젝트에 모든 단계가 필요한 것은 아닙니다.** 인터뷰에서 프로젝트의 규모를 기록하고, 문서를 작성하는 명령어는 그 규모에 맞추도록 지시받습니다. 주말에 만드는 도구라면 규칙 약 열 개와 RFC 한 개에서 세 개 정도입니다. 아직 이를 보여주는 예제는 없습니다. todo-cli 실행의 규칙과 RFC는 이 변경 이전에 작성되었으며, 이 변경이 없을 때 어떻게 되는지를 보여줍니다(478줄에 규칙 56개). 이미 가진 코드베이스에 기능 하나를 추가하려면 `/document-existing`을 한 번 실행한 뒤, 그 기능에 대해 `/manage-changes`, `/generate-rfcs`(기존 계획을 확장합니다), `/implement-rfc`를 실행하세요. RFC의 기준이 이미 테스트 방법을 설명하고 있다면 `/test-strategy`는 선택 사항입니다.

**아니면 예제로 시험해 보세요.** `before/` 폴더는 완성된 것처럼 보이지만, 그렇지 않습니다. 원본은 비교용으로 남겨 두도록 복사해서 사용하세요:

```bash
git clone https://github.com/nurettincoban/ai-prd-workflow.git
cp -r ai-prd-workflow/examples/url-shortener/before linksnip
ai-prd-workflow/install.sh linksnip
```

AI 도구에서 `linksnip`을 열고 `/workflow-status` 또는 `/verify-prd`(`install.sh`는 프로젝트 스킬을 설치하므로 접두사가 없습니다)를 실행한 뒤, 그 결과를 [우리가 직접 찾은 문제들](examples/url-shortener/README.md), 그리고 [우리의 실행](examples/url-shortener/after/)이 만들어 낸 결과와 비교해 보세요.

## 작동 방식

```mermaid
flowchart TB
    subgraph define ["1 · 무엇을 만들지 정의"]
        direction LR
        idea([💡 새 아이디어]) --> create["/create-prd"] --> verify["/verify-prd"]
        code([🗂️ 기존 코드]) --> document["/document-existing"] --> verify
    end
    subgraph plan ["2 · 어떻게 만들지 계획"]
        direction LR
        features["/extract-features"] --> rules["/generate-rules"] --> rfcs["/generate-rfcs"] --> tests["/test-strategy"]
    end
    subgraph build ["3 · RFC를 하나씩 구현"]
        direction LR
        implement["/implement-rfc"] --> review["/review-rfc"]
        review -.->|다음 RFC| implement
    end
    subgraph anytime ["언제든지"]
        direction LR
        changes["/manage-changes"] ~~~ status["/workflow-status"]
    end
    define --> plan --> build
    build ~~~ anytime
```

| 명령어 | 하는 일 | 작성하는 파일 | 프롬프트 |
|---|---|---|---|
| `/create-prd` | 아이디어에 대해 한 번에 몇 가지씩 질문하며 인터뷰합니다 | `PRD.md` | [보기](interactive-prd-creation-prompt.md) |
| `/document-existing` | 기존 코드베이스를 읽은 뒤, 코드만으로는 알 수 없는 것을 묻습니다 | `PRD.md`, `FEATURES.md`, `RULES.md` | [보기](document-existing-prompt.md) |
| `/verify-prd` | 빠진 부분, 모순, 쓰인 그대로는 구현할 수 없는 요구사항을 찾습니다 | `PRD.md`, `PRD-REVIEW.md` | [보기](prd-comprehensive-verification-prompt.md) |
| `/extract-features` | 요구사항을 영구 ID와 MoSCoW 우선순위를 가진 기능으로 바꿉니다 | `FEATURES.md` | [보기](prd-to-features-prompt.md) |
| `/generate-rules` | 에이전트가 따라야 할 표준을 정하고, 의존성 버전은 레지스트리에서 확인합니다 | `RULES.md` | [보기](prd-to-rules-prompt.md) |
| `/generate-rfcs` | 작업을 의존 관계 순서의 작은 RFC로 나눈 뒤, '처음 읽는 사람'에게 하나씩 빠진 부분을 점검하게 합니다 | `RFCs/`, `RFCS.md` | [보기](prd-to-rfcs-prompt.md) |
| `/test-strategy` | 테스트를 작성하기 전에 RFC별 테스트를 계획합니다 | `TEST-STRATEGY.md` | [보기](testing-strategy-prompt.md) |
| `/implement-rfc <id>` | 계획을 세우고 승인을 기다린 뒤 코드를 작성하고, 빌드와 테스트를 실행해 각 인수 기준을 증명합니다 | 코드, RFC 상태 | [보기](implementation-prompt-template.md) |
| `/review-rfc <id>` | 새 컨텍스트에서 RFC, 규칙, 테스트 계획에 비추어 코드를 리뷰합니다 | `reviews/` | [보기](code-review-prompt.md) |
| `/manage-changes` | 변경 사항을 과거의 결정과 규칙에 비추어 확인한 뒤, 영향받는 모든 파일을 함께 갱신합니다 | `changes/` | [보기](prd-change-management-prompt.md) |
| `/workflow-status` | 무엇이 끝났고, 무엇이 어긋났으며, 다음에 무엇을 할지 보고합니다 | — | [보기](workflow-status-prompt.md) |

워크플로를 지탱하는 몇 가지 규칙:

- **계획하고, 승인받고, 그다음에 코딩한다.** `/implement-rfc`는 계획을 제시한 뒤 멈추고 사용자를 기다립니다.
- **새로운 눈으로 리뷰한다.** `/review-rfc`는 같은 대화에서 작성된 코드는 리뷰하지 않습니다. Claude Code에서는 자동으로 별도의 컨텍스트에서 실행됩니다.
- **ID는 절대 바뀌지 않는다.** 요구사항, 기능, 규칙, RFC는 ID로 서로를 참조합니다. 참조가 끊기거나 Must-have 기능에 RFC가 없으면 [`scripts/trace-check.py`](scripts/trace-check.py)가 실패하며, 각 명령어가 이를 자동으로 실행합니다.
- **파일끼리 어긋날 때는** `PRD.md`가 `FEATURES.md`보다 우선하고, 그다음이 `RULES.md`, 마지막이 RFC입니다. 명령어는 어떤 파일을 따랐는지 밝히고, 다른 파일을 수정 대상으로 표시합니다.

## 왜 이 워크플로인가

사용하는 코딩 에이전트에는 아마 플랜 모드가 있을 것입니다. 플랜 모드는 하나의 작업을 계획합니다. 이 워크플로는 제품을 계획합니다:

| 내장 플랜 모드 | 이 워크플로 |
|---|---|
| 하나의 작업을 계획한다: "이걸 어떻게 만들지?" | 제품을 계획한다: 무엇을, 누구를 위해 만들고, 무엇을 범위에서 제외할지? |
| 계획은 세션과 함께 사라진다 | PRD, 기능, 규칙, RFC가 남는다 —— 세션, 모델, 도구, 팀원을 넘어서 |
| 요청을 있는 그대로 받아들인다 | 먼저 인터뷰를 해서, 코드가 생기기 전에 결정을 기록으로 남긴다 |
| "괜찮아 보이는지"로 코드를 리뷰한다 | 문서화된 인수 기준에 비추어 리뷰하고, 파일끼리 대조한다 |

둘은 함께 작동합니다: `/generate-rfcs`가 다음 작업 단위를 정하고, `/implement-rfc`가 에이전트의 플래너에게 작고 명확한 작업을 넘깁니다.

**이럴 때 쓰세요:** 몇 주에 걸친 개발, 그리고 AI로 진지하게 만드는 모든 것 —— 코드 품질보다 범위가 불어나는 것과 잊힌 결정이 더 큰 타격이 되는 경우입니다. **이럴 때는 필요 없습니다:** 한 줄짜리 수정.

스펙 주도 개발(spec-driven development. GitHub Spec Kit, Amazon Kiro 등)을 알고 있다면, 같은 아이디어입니다. 작업 단위는 RFC이고, 도입해야 할 CLI나 프레임워크가 없으며, 문서들을 서로 대조하는 스크립트가 있습니다. [2025년 3월](https://github.com/nurettincoban/ai-prd-workflow/commit/0993e28)부터 RFC 주도로 진행해 왔습니다.

## 근거

이 절에서 확인할 수 있는 것은 모두 여기에서 확인할 수 있습니다:

- **[url-shortener 예제](examples/url-shortener/)** —— v2.0 명세, 우리가 그 안에서 직접 찾은 문제들, 그리고 3.1.0 명령어로 그 명세를 끝까지 실행한 전체 기록입니다(그 뒤 프롬프트가 바뀌었으며, 예제에 그 내용이 적혀 있습니다). 우리 목록을 한 번도 보지 않은 새 컨텍스트에서의 실행이 PRD 문제 10개 중 10개(`/verify-prd`)를 찾아냈고, 문서 간 문제는 13개 중 11개를 `/workflow-status` 세 번의 실행 모두에서 찾아냈으며, 우리가 놓친 문제도 몇 가지 더 찾았습니다. 이 예제에서 수동으로 실행한 두 번째 모델의 콜드 리드는, 생성된 RFC 때문에 구현자가 추측해야 했을 곳을 150군데 넘게 찾아냈습니다. 그 [보고서](examples/url-shortener/cold-reads/)도 함께 있습니다. `/workflow-status`의 세 번의 실행을 제외하면, 모두 한 모델의 단일 실행입니다.
- **[todo-cli 예제](examples/todo-cli/)** —— 터미널용 할 일 목록에 대한 열 줄짜리 아이디어를 리뷰를 마친 코드와 통과하는 테스트 91개까지 진행한 실행입니다. 모든 단계를 Claude Sonnet 5.5로 진행했고 질문에 답한 사람은 없었습니다. 리뷰가 무엇을 왜 되돌려 보냈는지, 실행이 사용자를 대신해 내린 단 하나의 결정, 그리고 외부 비평가의 버그 보고서를 `/manage-changes`로 처리한 과정을 보여줍니다. 버그는 해당 RFC로 되돌려졌고, `td`가 해야 할 일에 대한 네 가지 변경은 사용자를 기다립니다.
- **[평가 스위트](evals/)** —— 같은 검사를 워크플로가 있을 때와 없을 때 모두, 여러분 자신의 계정으로 실행하므로 차이를 직접 측정할 수 있습니다. PRD 문제 10개와 문서 간 문제 13개 중 7개, 즉 정규 표현식으로 안정적으로 알아볼 수 있는 것들을 채점합니다. [우리의 실행](evals/README.md#results)에서는 PRD 리뷰와 ID 유지에서 차이가 없었는데, 일반 에이전트도 그만큼 잘했기 때문입니다. 문서 간 검사에서는 작은 차이가 있었고, 각각 세 번 실행해 0.81 대 0.71이었습니다.

<p align="center">
  <img src=".github/demo-workflow-status.svg" width="860" alt="v2.0 예제를 점검하는 /workflow-status: F7에 해당하는 RFC가 없고 RFCS.md도 없어서 추적성 검사가 실패하고, 이어서 문서들을 서로 대조한 결과 UI를 만드는 RFC가 없다는 점, HTTP 301 캐싱 때문에 클릭 수가 제대로 집계되지 않는다는 점 등 20개의 불일치가 발견됨">
</p>
<p align="center"><sub>v2.0 예제에 대해 실제로 <code>/workflow-status</code>를 실행한 결과를 요약해 재생한 것입니다. <a href="examples/url-shortener/workflow-status-on-before.md">전체 보고서</a></sub></p>

각 단계는 프로젝트를 서로 다른 각도에서 보고, 다른 단계가 찾지 못하는 문제를 찾아냅니다. 우리는 이 워크플로로 TypeScript 라이브러리를 처음부터 끝까지 만들면서 이를 확인했습니다. 그 라이브러리는 공개되어 있지 않으므로, 이 표는 증명이 아니라 현장 보고로 봐 주세요:

| 단계 | 무엇을 잡아냈나 | 왜 이 단계만 잡아낼 수 있었나 |
|---|---|---|
| `/verify-prd` | PRD 자신의 규칙에 어긋나는 함수, 지정되지 않은 색 공간, 숨겨진 렌더링 의존성 | 명세를 레퍼런스 구현과 비교했다 |
| RFC의 엣지 케이스 | 고정한 TypeScript 버전이 빌드를 깨뜨린다는 것, 클론 앨리어싱 버그 | 아직 존재하지 않는 코드에 대해 추론했다 |
| `/review-rfc` | 에러 경로에서의 지오메트리 누수, 검증되지 않은 `NaN` 입력 | 17개의 인수 기준은 이미 모두 통과한 상태였다 |
| `/test-strategy` | 법선이 유한한지 한 번도 확인하지 않아 퇴화한 지오메트리가 검게 렌더링되었지만, 테스트는 모두 통과했다 | 지금 있는 테스트가 아니라 있어야 할 테스트를 묻는다 |
| `/workflow-status` | RFC는 완료로 보고되었는데, 필수 파일 두 개가 만들어지지 않았다 | 주장을 디스크의 파일과 대조했다 |
| RFC에서 나온 CI | peer 의존성 범위가 잘못되어 있었다: 배포된 세 버전에서 테스트가 실패했다 | 버전마다 테스트를 실제로 실행했다 |
| 처음 읽는 사람의 점검 | 스스로 모순되는 RFC, 운이 좋아야만 통과하는 인수 기준 | 작성자는 여러 번 읽고도 놓쳤다 |

가장 인상적인 결과: 코드가 하나도 없던 시점에, 한 RFC의 엣지 케이스 절이 빌드 플러그인이 아직 TypeScript 7을 지원하지 않으리라는 것을 예측하고 대체 버전까지 적어 두었습니다. 실제로 그대로 일어났습니다. 타입 검사는 내내 통과했기 때문에, 문제는 빌드를 실제로 실행했을 때에만 드러났습니다.

ID도 지켜졌습니다. 프로젝트 도중에 PRD가 바뀌었을 때, 새 에이전트가 `/extract-features`를 다시 실행했고, 번호를 다시 매기는 대신 새 기능을 끝에 추가했습니다 —— 아무도 시키지 않았는데도요. RFC가 기능을 번호로 참조하고 있었기 때문입니다.

## 설치 옵션

`install.sh`는 각 도구가 스킬을 찾는 위치에 스킬을 넣어 줍니다:

| 도구 | 폴더 | 명령어 실행 |
|---|---|---|
| Claude Code | `.claude/skills/` 또는 플러그인 | `/create-prd` (플러그인: `/prd-workflow:create-prd`) |
| GitHub Copilot (VS Code, CLI) | `.agents/skills/` | `/create-prd` |
| Cursor | `.agents/skills/` | `/create-prd` (`/` 메뉴에서) |
| Gemini CLI | `.agents/skills/` | `/create-prd` |
| OpenCode | `.agents/skills/` | `/create-prd` |
| Devin | `.agents/skills/` | `/create-prd` |
| Codex | `.agents/skills/` | `$create-prd` 또는 `/skills`에서 선택 |

이 저장소를 클론한 곳에서:

```bash
./install.sh /path/to/your/project            # 두 폴더 모두 (기본값)
./install.sh /path/to/your/project --claude   # Claude Code만
./install.sh /path/to/your/project --agents   # 나머지 도구만
```

- `install.sh`는 사용자가 수정한 스킬을 절대 덮어쓰지 않습니다. `--force`는 백업을 저장한 뒤 교체합니다.
- `--ref <tag>`로 특정 [태그된 릴리스](https://github.com/nurettincoban/ai-prd-workflow/tags)를 설치합니다. curl 명령에서는 `main`을 같은 태그로 바꾸세요: `…/ai-prd-workflow/<tag>/install.sh | bash -s -- . --ref <tag>`.
- v2에서 업그레이드하나요? `--remove-legacy`를 붙이면 이전 명령어 파일을 백업 폴더로 옮깁니다.
- `bash`가 필요하고, 추적성 검사에는 `python3`가 필요합니다. 명령어는 프로젝트 루트에 `PRD.md`, `FEATURES.md`, `RULES.md`, `RFCS.md`, `RFCs/`, `reviews/`를 작성하므로, 코드와 함께 커밋하세요. 제거하려면 `install.sh`가 만든 스킬 폴더를 삭제하세요.
- 복사해서 붙여넣는 방식이 좋나요? `./copy-prompt.sh --list`로 프롬프트 목록을 보고, `./copy-prompt.sh <file>`로 하나를 클립보드에 복사합니다.

## 팁

- **질문에 답하세요.** 인터뷰형 명령어는 에이전트의 추측이 아니라 사용자의 실제 결정이 있을 때 가장 잘 동작합니다.
- **다음으로 넘어가기 전에 각 파일을 읽어 보세요.** PRD를 고치는 데는 몇 분이면 되지만, 잘못된 PRD 위에 쌓은 코드를 고치는 데는 며칠이 걸립니다.
- **규칙을 컨텍스트에 유지하세요.** 에이전트 설정(`CLAUDE.md`, `AGENTS.md`, `.cursor/rules/`)에서 `RULES.md`를 참조하세요. 방법은 `/generate-rules`가 제안합니다.
- **가능하면 병렬로 진행하세요.** RFC는 선언된 선행 RFC가 끝나는 즉시 시작할 수 있습니다. 혼자 작업한다면 번호 순서대로 진행하면 됩니다.

## 기여하기

[CONTRIBUTING.md](CONTRIBUTING.md)를 참고하세요. 루트에 있는 프롬프트 파일이 원본이며, 나머지는 모두 여기서 생성되거나 이를 기준으로 검사됩니다.

## 감사의 말

이 프로젝트를 지원하고 오픈소스 프로그램에 받아 준 [Anthropic](https://www.anthropic.com)에 감사드립니다.

## 라이선스

MIT —— [LICENSE](LICENSE)를 참고하세요.

---

<p align="center">이 워크플로 덕분에 엉뚱한 것을 만들지 않았다면 ⭐를 눌러 주세요. 더 많은 사람이 이 프로젝트를 찾는 데 도움이 됩니다.</p>
