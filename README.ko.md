<div align="center">

<a href="https://nurettincoban.github.io/ai-prd-workflow/"><img src=".github/social-preview.png" width="820" alt="AI PRD Workflow, 명세를 위한 lock 파일: 규칙, 기능, 코드가 요구사항 FR-3을 근거로 작성된 뒤 그 문구가 바뀌어 검사가 실패하는 모습"></a>

# AI PRD Workflow

**명세를 위한 lock 파일입니다. 무언가가 요구사항 위에 만들어진 뒤 그 문구가 바뀌면, Python 스크립트 하나가 CI를 실패시킵니다.<br>그런 명세를 에이전트와 함께 작성하는 프롬프트도 함께 제공합니다.**

[![CI](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml/badge.svg)](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/nurettincoban/ai-prd-workflow?style=flat&color=orange)](https://github.com/nurettincoban/ai-prd-workflow/stargazers)

**[내 명세에 사용하기](#직접-작성한-문서에-검사-사용하기)** · **[CI에 추가하기](#ci에서-사용하기)** · **[프롬프트 설치](#프롬프트-설치)** · **[전체 실행 기록](examples/cronnext/)** · **[Spec Kit 등과의 비교](#다른-도구와의-비교)** · **[근거와 한계](#근거와-한계)**

[English](README.md) · [简体中文](README.zh-CN.md) · [Türkçe](README.tr.md) · [日本語](README.ja.md) · 한국어 · [Español](README.es.md)

</div>

> [!NOTE]
> 이 번역은 영어 README보다 늦게 갱신될 수 있습니다. 내용이 다르면 [영어판](README.md)을 기준으로 합니다.

에이전트가 요구사항을 바탕으로 코드를 만들었습니다. 그 뒤 누군가 요구사항의 한 문장을 바꿨습니다. 모든 링크는 여전히 유효하고 테스트도 통과하지만, 코드는 이제 명세와 정반대로 동작합니다. 다음 에이전트는 먼저 연 파일을 믿습니다.

이 저장소는 그 문장 위에 만들어진 것을 누군가 다시 읽을 때까지 빌드를 실패시킵니다:

```
FAIL  FR-3 in PRD.md was reworded after CLI-3 (rule), F8 (feature), NAME-2 (rule) were written against it
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
        built on those: RFC-002 with its test plan and code, RFC-003 with its test plan and code, RFC-004 with its test plan and code
        reread each, fix what no longer holds, then: --accept CLI-3:FR-3 F8:FR-3 NAME-2:FR-3
```

지금 바로 시험해 보세요. Python만 있으면 됩니다. 설치도, 모델도, API 키도 필요 없습니다.

```bash
git clone https://github.com/nurettincoban/ai-prd-workflow.git
cp -r ai-prd-workflow/examples/todo-cli td && cd td
python3 ../ai-prd-workflow/scripts/trace-check.py . --accept    # 프로젝트의 현재 상태를 기록
sed -i.bak 's/It is not an error to mark/It is an error to mark/' PRD.md
python3 ../ai-prd-workflow/scripts/trace-check.py .             # 수정이 어디까지 닿았는지 확인
```

실패 두 건이 출력됩니다. 첫 번째는 누가 심어 둔 것이 아닙니다. 예제의 테스트 계획이 기준 하나를 빠뜨렸습니다. 두 번째는 방금 한 수정이며, 위에 보인 그대로입니다.

아직 명세가 없나요? [프롬프트부터 시작하세요](#프롬프트-설치). 검사도 함께 설치됩니다.

**제공하는 것**

- **스크립트 하나와 GitHub Action 하나.** [`trace-check.py`](scripts/trace-check.py)는 계획 문서들이 서로 일치하는지, 그리고 무언가가 그 위에 만들어진 뒤 문구가 바뀐 문서가 없는지 확인합니다. 표준 라이브러리만 사용하고, 토큰을 쓰지 않으며, 매번 같은 답을 냅니다.
- **평범한 markdown 프롬프트 11개.** Claude Code, Codex, Copilot, Cursor, Gemini CLI, OpenCode, Devin용 스킬로 설치됩니다. 아이디어나 이미 있는 코드베이스에서 출발해 요구사항(`PRD.md`, 제품 요구사항 문서), 기능, 규칙, RFC(작업 단위마다 하나씩 쓰는 짧은 명세), 코드, 리뷰까지 진행하며, 모든 항목에 스크립트가 검사하는 영구 ID를 부여합니다.

**이것이 아닌 것:** 더 똑똑한 리뷰어가 아닙니다. [우리의 실행](evals/README.md)에서, 명세를 리뷰하거나 어긋난 부분을 찾으라고 요청받은 일반 에이전트는 이 프롬프트를 쓴 에이전트만큼 잘했습니다. 프롬프트를 설치할 가치는 한 가지에 있습니다. 검사에 필요한, 안정적인 ID가 있는 문서를 작성해 준다는 점입니다. 검사의 가치는 아무도 물어볼 생각을 하지 않을 때에도 실행된다는 점에 있습니다.

## 검사의 작동 방식

`trace-check.py --accept`는 `trace-lock.json`을 작성하며, 이 파일은 커밋합니다. 다른 무언가가 근거로 삼아 작성된 모든 요구사항, 규칙, 기능, 인수 기준의 문구가 여기에 담깁니다. 그중 하나가 바뀌면, 이전 문구를 근거로 작성된 모든 것이 누군가 다시 읽고 새 문구를 항목별로 수락할 때까지 실패합니다. 서식 변경은 변경으로 보지 않습니다. Status, Owner, Release, Tested처럼 이름으로 보아 작업을 추적하는 표의 열도 마찬가지입니다([전체 목록](CONTRIBUTING.md#what-the-check-ignores)). Notes 열의 변경은 변경으로 봅니다.

- **변경을 테스트까지 따라갑니다.** 테스트에 그 테스트가 증명하는 기준을 태그(`RFC-003#7`)로 달아 두면, 기준의 문구가 바뀌었을 때 다시 봐야 할 테스트 파일을 알려 줍니다. (todo-cli 예제는 이 태그가 생기기 전에 만들어졌으므로, 위의 실행은 테스트 계획에서 멈춥니다.)
- **수정하기 전에 물어보세요.** `--impact FR-3`은 요구사항에 의존하는 모든 것을 나열합니다.
- **기본적인 항목도 확인합니다.** 존재하지 않는 ID의 인용, 어떤 RFC도 다루지 않는 Must-have 기능, 뒤의 RFC에 의존하는 RFC, 테스트가 계획되지 않은 기준, 마지막 리뷰가 실패했는데 Reviewed로 표시된 RFC 등입니다.

**검사가 보지 못하는 것.** 의미가 아니라 문구를 비교합니다. 변경이 중요한지는 여러분이나 에이전트가 판단합니다. 코드도 읽지 않습니다. "만들어졌는지"는 `RFCS.md`의 Status에서 가져오고, 테스트는 태그로만 알아봅니다. 이 아이디어는 [Doorstop](https://doorstop.readthedocs.io/)처럼 안전이 중요한 소프트웨어를 위한 요구사항 도구에서 왔으며, 거기서는 *suspect link*라고 부릅니다.

### 직접 작성한 문서에 검사 사용하기

프롬프트는 필요 없습니다. 검사가 따라갈 수 있는 최소 구성은 파일 세 개입니다. ID가 있는 요구사항, 어떤 요구사항을 구현하는지 적은 작업, 그리고 어떤 작업이 구현되었는지 알려 주는 목록입니다.

```markdown
<!-- PRD.md -->
- **FR-1**: An invoice can be exported as CSV.

<!-- RFCs/RFC-001-export.md -->
**Requirements**: FR-1

## Acceptance criteria

1. The export has one row per line item

<!-- RFCS.md -->
| RFC | Status |
|---|---|
| RFC-001 | Implemented |
```

[`trace-check.py`](scripts/trace-check.py)를 프로젝트에 복사하고, `--accept`를 붙여 한 번 실행한 뒤, `trace-lock.json`을 커밋하세요. 그때부터 CSV를 XLSX로 바꾸면, 누군가 RFC-001을 다시 읽고 `--accept RFC-001:FR-1`로 수락할 때까지 실패합니다.

필요한 것은 다음과 같으며, 빠져 있으면 스크립트가 알려 줍니다. `FR-`, `NFR-`, `REQ-`, `US-`로 번호를 매긴 요구사항(`REQ-AUTH-001`과 `FR-2.1`도 됩니다). 작업마다 구현하는 요구사항(또는 `none`)과 `## Acceptance criteria` 절(테스트가 특정 기준을 지목할 수 있어야 한다면 번호를 매깁니다). 그리고 Status입니다. 스크립트가 모르는 Status는 구현된 것으로 간주합니다. 기준 절 안의 번호 없는 글도 `rest`라는 이름으로 추적합니다. 구현된 작업을 추적할 수 없으면 검사는 실패합니다. 조용히 통과하면 승인한 것처럼 보이기 때문입니다. 문서가 이런 모양과 전혀 다르다면, 문서를 억지로 맞추기보다 다른 도구를 쓰는 편이 빠릅니다.

### CI에서 사용하기

```yaml
# .github/workflows/spec.yml
on: pull_request
jobs:
  spec:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: nurettincoban/ai-prd-workflow@v3.3.0   # 또는 커밋으로 고정
```

요구사항을 바꾸고 나머지를 잊은 pull request는 실패합니다. lock 파일이나 그 안의 항목을 삭제한 pull request도 실패합니다. 에이전트는 다시 읽지 않고도 수락할 수 있으며, 어떤 스크립트도 이를 알아낼 수 없습니다. 그래서 job summary에는 해당 pull request가 수락한 내용이 이전 문구와 새 문구를 나란히 놓은 형태로, 사람이 볼 수 있는 곳에 나열됩니다:

```
Accepted since main. Whoever reviews this should agree that each was reread:
NOTE  FR-3, accepted for CLI-3, F8, NAME-2
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
```

- **먼저 `trace-lock.json`을 커밋하세요.** 이 파일이 없어도 검사는 끊어진 참조를 찾지만, 문구 변경은 찾지 못하며 그 사실을 알려 줍니다. 파일이 있으면, 여느 lock 파일처럼, 기록하지 않고 문서를 추가하거나 작업을 끝낸 pull request도 실패합니다.
- **pull request만 지킵니다.** 직접 push하면 lock 파일을 아무도 모르게 바꿀 수 있으므로 브랜치를 보호하세요.
- **문서가 하위 폴더에 있나요?** `with:` 아래에 `path: docs`를 지정하고, 태그를 찾을 수 있도록 `tests: tests`(저장소 루트 기준)도 지정하세요.
- **두 브랜치가 모두 작업을 추가하면 보통 lock 파일에서 충돌이 납니다.** 평소처럼 병합한 뒤 ID 없이 `--accept`를 실행하세요. 양쪽이 기록한 내용을 합치고, 새로 수락하는 것은 없습니다.

## 다른 도구와의 비교

2026년 12월 기준으로 각 도구의 자체 문서에 적힌 내용입니다:

| | 문서들을 서로 대조함 | 코드가 만들어진 뒤 바뀐 요구사항을 알아차림 | 모델 없이 CI에서 실행됨 |
|---|---|---|---|
| [Spec Kit](https://github.com/github/spec-kit) | 예: 에이전트 명령어 [`/speckit-analyze`](https://github.com/github/spec-kit/blob/main/templates/commands/analyze.md) | 에이전트 명령어 [`/speckit-converge`](https://github.com/github/spec-kit/blob/main/templates/commands/converge.md)가 코드를 현재 시점의 명세와 비교함. "does **not** track changes" | 설명 없음 |
| [Kiro](https://kiro.dev/docs/specs/best-practices/) | 검사 없음: 설계를 갱신해 달라고 요청한 뒤 작업을 동기화함 | 자동이 아님 | 설명 없음 |
| 명세에 CODEOWNERS 규칙을 건 `git diff` | 아니요 | 사람은 수정 내용을 보지만, 그 위에 무엇이 만들어졌는지 알려 주는 것은 없고, 병합 후에 열린 채로 남는 것도 없음 | 예 |
| [Coherence](https://github.com/fireharp/coherence), [spec-drift](https://docs.rs/crate/spec-drift/0.2.0) | 코드와 문서를 대조: 링크, 심볼, 명령, 예제 | 개별 요구사항에 대해서는 아니요 | 예 |
| [OpenFastTrace](https://github.com/itsallcode/openfasttrace/blob/main/doc/user_guide.md) | 예, ID로, 소스 코드의 태그까지 | 예, 작성자가 리비전 번호를 직접 올리면 | 예 |
| [Doorstop](https://github.com/doorstop-dev/doorstop/blob/develop/docs/cli/validation.md) | 예, ID로, 파일 하나에 하나씩 둔 요구사항을 대상으로 | 예: 같은 아이디어이며, 인증 대상 소프트웨어용으로 만들어짐. [Requiem](https://danieleades.github.io/requiem/maintaining/fingerprints.html)은 같은 종류의 더 새로운 도구임 | 예 |
| **이 도구** | 예, ID로 | **예, 요구사항별·기준별로. 다시 읽어야 할 구현된 작업과 태그가 달린 테스트를 알려 줌** | **예** |

Spec Kit과 Kiro는 훨씬 널리 쓰이며, Kiro는 에디터에 내장되어 있습니다. 계획을 잘 세우는 에이전트가 필요하고, 구현한 뒤에는 명세를 고치지 않는다면 그 도구들을 쓰세요. 이 검사는 Spec Kit의 `specs/` 폴더를 읽지 않습니다. 문서는 위의 세 파일과 같은 모양이어야 합니다. 감사를 위해 요구사항을 작성하거나, 요구사항마다 파일 하나를 두는 것이 괜찮다면 Doorstop을 쓰세요. 이 도구는 그 중간의 경우를 위한 것입니다. 에이전트가 그것을 바탕으로 만들고 계속 바뀌는, 평범한 markdown 파일 몇 개입니다.

## 근거와 한계

- **검사는 규모가 큰 예제 프로젝트 2개를 올바르게 읽습니다.** 두 프로젝트를 합쳐 521개 줄에는 그 줄을 근거로 작성된 다른 무언가가 있습니다. [`measure-drift.py`](scripts/measure-drift.py)가 각 줄의 문구를 차례로 바꾸면 521개가 모두 표시됩니다. 서식만 다시 잡으면 하나도 표시되지 않습니다. CI는 push할 때마다 이를 반복합니다. [`fuzz-trace-check.py`](scripts/fuzz-trace-check.py)는 다양한 작성 방식으로 생성한 작은 프로젝트에 같은 작업을 합니다. 둘 다 파서가 이런 문서를 읽을 수 있다는 것을 보여줄 뿐, 실제 프로젝트가 얼마나 자주 어긋나는지는 보여주지 않습니다.
- **에이전트가 어긋난 부분을 더 잘 찾게 해 주지는 않습니다.** [18번의 실행](evals/README.md#does-the-drift-check-help-an-agent)에서, 찾으라는 지시를 받은 에이전트는 이 검사가 있든 없든 바뀐 요구사항을 찾았습니다. 두 프로젝트 중 하나에서는 검사를 사용한 세 번 중 두 번이 8개 중 8개 대신 8개 중 7개로 더 나빴는데, 검사가 아무 말도 하지 않는 것을 믿었기 때문입니다.
- **리뷰 프롬프트는 일반 에이전트보다 낫지 않습니다.** [우리의 평가 실행](evals/README.md#results)에서는 PRD 리뷰와 ID 유지에서 차이가 없었고, 문서 간 모순을 찾는 데서는 작은 차이가 있었으며, 각각 세 번 실행해 0.81 대 0.71이었습니다. 이 실행은 버전 3.2.0을 사용했습니다. 어긋남 검사를 다루는 케이스는 [아직 실행하지 않았습니다](evals/#running-it).
- [**todo-cli**](examples/todo-cli/)는 열 줄짜리 아이디어를 Claude Sonnet 5.5가 리뷰를 마친 코드와 테스트 91개까지 진행한 예제로, 질문에 답한 사람은 없었습니다. 504줄짜리 프로그램에 규칙 56개는 과한 절차이며, 이 예제는 프로젝트 규모에 맞춰 조정하는 기능보다 먼저 만들어졌습니다.
- [**cronnext**](examples/cronnext/)는 현재 프롬프트로 실행한 더 작은 예제로, 코드 275줄과 테스트 37개가 있으며, 코드가 만들어진 뒤 요구사항이 실제로 바뀌었습니다. 검사가 무엇을 알렸고 그다음에 어떻게 되었는지 보여줍니다.
- [**url-shortener**](examples/url-shortener/)는 완성된 것처럼 보였던 명세, 그 안의 문제들, 그리고 명령어가 그로부터 만든 계획입니다. RFC 12개이며 코드는 없습니다.
- **비공개 라이브러리에 대한 [현장 보고](docs/field-report.md)입니다.** 여러분이 직접 확인할 수는 없습니다.

## 프롬프트 설치

검사는 프롬프트 없이도 동작합니다. 프롬프트는 문서를 대신 작성해 줍니다. Claude Code에서는 플러그인을 설치합니다:

```
/plugin marketplace add nurettincoban/ai-prd-workflow
/plugin install prd-workflow@ai-prd-workflow
```

> [!IMPORTANT]
> 지금 Claude Code를 재시작하세요. 실행 중인 세션은 새 스킬을 인식하지 못해서 첫 명령이 `Unknown skill`로 실패합니다. 설치가 잘못된 것처럼 보이지만, 세션이 오래되었을 뿐입니다.

그다음 인터뷰를 시작하고, 결과를 리뷰합니다:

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

같은 이유로 설치한 뒤에는 도구를 재시작하세요. Codex에서는 `/create-prd` 대신 `$create-prd`를 입력합니다. 채팅 어시스턴트(ChatGPT, Claude.ai 등)에서는 [명령어 표](#명령어)에서 프롬프트를 복사해 붙여넣으세요.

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

**모든 프로젝트에 모든 단계가 필요한 것은 아닙니다.** 인터뷰에서 프로젝트의 규모를 기록하고, 이후의 명령어는 그 규모에 맞춰 조정합니다. 이미 가진 코드에 기능을 추가하려면 `/document-existing`을 한 번 실행한 뒤 `/manage-changes`, `/generate-rfcs`, `/implement-rfc`를 실행하세요. 이미 명세가 있다면 `/verify-prd`부터 시작하세요.

## 명령어

| 명령어 | 하는 일 | 작성하는 파일 | 프롬프트 |
|---|---|---|---|
| `/create-prd` | 아이디어에 대해 한 번에 몇 가지씩 질문하며 인터뷰합니다 | `PRD.md` | [보기](interactive-prd-creation-prompt.md) |
| `/document-existing` | 기존 코드베이스를 읽은 뒤, 코드만으로는 알 수 없는 것을 묻습니다 | `PRD.md`, `FEATURES.md`, `RULES.md` | [보기](document-existing-prompt.md) |
| `/verify-prd` | 빠진 부분, 모순, 쓰인 그대로는 구현할 수 없는 주장을 찾습니다 | `PRD.md`, `PRD-REVIEW.md` | [보기](prd-comprehensive-verification-prompt.md) |
| `/extract-features` | 요구사항을 영구 ID와 MoSCoW 우선순위를 가진 기능으로 바꿉니다 | `FEATURES.md` | [보기](prd-to-features-prompt.md) |
| `/generate-rules` | 에이전트가 따라야 할 표준을 정하고, 의존성 버전은 레지스트리에서 확인합니다 | `RULES.md` | [보기](prd-to-rules-prompt.md) |
| `/generate-rfcs` | 작업을 의존 관계 순서의 작은 RFC로 나눈 뒤, 처음 읽는 사람에게 하나씩 빠진 부분을 점검하게 합니다 | `RFCs/`, `RFCS.md` | [보기](prd-to-rfcs-prompt.md) |
| `/test-strategy` | 테스트를 작성하기 전에 RFC별 테스트를 계획합니다 | `TEST-STRATEGY.md` | [보기](testing-strategy-prompt.md) |
| `/implement-rfc <id>` | 계획을 세우고 승인을 기다린 뒤 코드를 작성하고, 빌드와 테스트를 실행해 각 기준을 증명합니다 | 코드, RFC 상태 | [보기](implementation-prompt-template.md) |
| `/review-rfc <id>` | 새 컨텍스트에서 RFC, 규칙, 테스트 계획에 비추어 코드를 리뷰합니다 | `reviews/`, RFC 상태 | [보기](code-review-prompt.md) |
| `/manage-changes` | 변경 사항을 과거의 결정과 규칙에 비추어 확인한 뒤, 영향받는 모든 문서를 함께 갱신합니다 | `changes/`, 영향받는 문서 | [보기](prd-change-management-prompt.md) |
| `/workflow-status` | 무엇이 끝났고, 무엇이 어긋났으며, 다음에 무엇을 할지 보고합니다 | — | [보기](workflow-status-prompt.md) |

`/implement-rfc`는 계획을 제시한 뒤 멈추고 사용자를 기다리며, `/review-rfc`는 같은 대화에서 작성된 코드는 리뷰하지 않습니다. 파일끼리 어긋날 때는 `PRD.md`가 `FEATURES.md`보다 우선하고, 그다음이 `RULES.md`, 마지막이 RFC입니다. 명령어는 어떤 파일을 따랐는지 밝히고, 다른 파일을 수정 대상으로 표시합니다.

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

- `install.sh`는 사용자가 수정한 `SKILL.md`를 절대 덮어쓰지 않습니다. `--force`는 백업을 저장한 뒤 교체합니다. 함께 배포되는 `scripts/`는 항상 릴리스를 따릅니다. 오래된 `trace-check.py`는 더 새로운 lock 파일을 읽을 수 없기 때문입니다.
- `--ref <tag>`로 특정 [태그된 릴리스](https://github.com/nurettincoban/ai-prd-workflow/tags)를 설치합니다(검사에는 v3.3.0 이상이 필요합니다). curl 명령에서는 `main`을 같은 태그로 바꾸세요: `…/ai-prd-workflow/<tag>/install.sh | bash -s -- . --ref <tag>`.
- v2에서 업그레이드하나요? `--remove-legacy`를 붙이면 이전 명령어 파일을 백업 폴더로 옮깁니다.
- `bash`가 필요하고, 추적성 검사에는 `python3`가 필요합니다. 명령어는 markdown 파일, `RFCs/`, `reviews/`, `changes/`, `cold-reads/` 폴더, 그리고 프로젝트 루트의 `trace-lock.json`을 작성하므로, 코드와 함께 커밋하세요. 제거하려면 `install.sh`가 만든 스킬 폴더를 삭제하세요.
- 복사해서 붙여넣는 방식이 좋나요? `./copy-prompt.sh --list`로 프롬프트 목록을 보고, `./copy-prompt.sh <file>`로 하나를 클립보드에 복사합니다.

## 기여하기

[CONTRIBUTING.md](CONTRIBUTING.md)를 참고하세요. 루트에 있는 프롬프트 파일이 원본이며, 나머지는 모두 여기서 생성되거나 이를 기준으로 검사됩니다. 이 프로젝트를 오픈소스 프로그램에 받아 준 [Anthropic](https://www.anthropic.com)에 감사드립니다.

MIT, [LICENSE](LICENSE)를 참고하세요.
