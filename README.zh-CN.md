<div align="center">

<a href="https://nurettincoban.github.io/ai-prd-workflow/"><img src=".github/social-preview.png" width="820" alt="AI PRD Workflow，规格的锁文件：检查失败，因为需求 FR-3 在一条规则、一个功能和代码依据它写成之后被改写了"></a>

# AI PRD Workflow

**给规格用的锁文件。当某条需求在已有内容建立于其上之后被改写，一个 Python 脚本会让 CI 失败。<br>另附一套提示词，用来和你的代理一起写出这样的规格。**

[![CI](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml/badge.svg)](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/nurettincoban/ai-prd-workflow?style=flat&color=orange)](https://github.com/nurettincoban/ai-prd-workflow/stargazers)

**[用在你自己的规格上](#在自己编写的文档上使用检查)** · **[加入 CI](#在-ci-中使用)** · **[安装提示词](#安装提示词)** · **[一次完整运行](examples/cronnext/)** · **[与 Spec Kit 等工具比较](#与其他工具比较)** · **[实证与局限](#实证与局限)**

[English](README.md) · 简体中文 · [Türkçe](README.tr.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md)

</div>

> [!NOTE]
> 本译文可能落后于英文版 README；如有出入，以[英文版](README.md)为准。

你的代理根据需求写出了代码。后来有人改了需求里的一句话。所有链接依然有效，测试依然通过，而代码的行为现在和规格正好相反。下一个代理先打开哪个文件，就相信哪个文件。

本仓库会让构建失败，直到有人重新读过建立在那句话之上的内容：

```
FAIL  FR-3 in PRD.md was reworded after CLI-3 (rule), F8 (feature), NAME-2 (rule) were written against it
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
        built on those: RFC-002 with its test plan and code, RFC-003 with its test plan and code, RFC-004 with its test plan and code
        reread each, fix what no longer holds, then: --accept CLI-3:FR-3 F8:FR-3 NAME-2:FR-3
```

现在就可以试。只需要 Python：无需安装，无需模型，无需 API 密钥。

```bash
git clone https://github.com/nurettincoban/ai-prd-workflow.git
cp -r ai-prd-workflow/examples/todo-cli td && cd td
python3 ../ai-prd-workflow/scripts/trace-check.py . --accept    # 记录项目当前的状态
sed -i.bak 's/It is not an error to mark/It is an error to mark/' PRD.md
python3 ../ai-prd-workflow/scripts/trace-check.py .             # 查看这次修改影响到哪里
```

它会打印两处失败。第一处并非有人埋下的：示例的测试计划漏掉了一条标准。第二处就是你的修改，如上所示。

还没有规格？[从提示词开始](#安装提示词)，检查会随它们一起安装。

**你会得到什么**

- **一个脚本和一个 GitHub Action。** [`trace-check.py`](scripts/trace-check.py) 检查各份计划文档彼此一致，并且没有哪一份在已有内容建立于其上之后被改写。只用标准库，不消耗 token，每次给出相同的结果。
- **11 个纯 markdown 提示词**，以技能（skills）的形式安装到 Claude Code、Codex、Copilot、Cursor、Gemini CLI、OpenCode 和 Devin 中。它们从一个想法或一个已有的代码库出发，依次产出需求（`PRD.md`，即产品需求文档）、功能、规则、RFC（每项工作一份简短规格）、代码和评审，并给所有内容分配脚本所检查的永久 ID。

**它不是什么：** 不是一个更聪明的评审者。在[我们自己的运行](evals/README.md)中，让一个普通代理评审规格或查找偏离，它做得和使用这些提示词的代理一样好。这些提示词值得安装只为一点：它们写出带稳定 ID 的文档，而检查需要这样的文档。检查的价值在于，即使没有人想到要问，它也照样运行。

## 检查的工作原理

`trace-check.py --accept` 会写出 `trace-lock.json`，你需要把它提交到仓库。它保存着所有被其他内容当作依据的需求、规则、功能和验收标准的文字。其中任何一条改动后，依据旧文字写成的所有内容都会失败，直到有人重新读过并逐项接受新文字。格式调整不算改动；名称表明其用于跟踪工作的表格列也不算，例如 Status、Owner、Release 或 Tested（[完整列表](CONTRIBUTING.md#what-the-check-ignores)）；Notes 列则算。

- **它把改动一直追踪到测试。** 给测试标注它所证明的验收标准（`RFC-003#7`），标准被改写时就会指出需要回头检查的测试文件。（todo-cli 示例早于这些标注，所以上面的运行止步于测试计划。）
- **修改之前先问一下。** `--impact FR-3` 列出所有依赖某条需求的内容。
- **常规问题它也检查。** 引用了不存在的 ID、没有任何 RFC 覆盖的 Must-have 功能、依赖后续 RFC 的 RFC、没有计划测试的标准、最近一次评审未通过却标记为 Reviewed 的 RFC。

**它看不到什么。** 它比较的是文字，不是含义：改动是否重要，由你或你的代理决定。它也不读你的代码。它根据 `RFCS.md` 中的 Status 判断某项是否"已构建"，并且只能通过标注认出测试。这个想法来自安全关键软件所用的需求工具，例如 [Doorstop](https://doorstop.readthedocs.io/)，它们称之为 *suspect link*。

### 在自己编写的文档上使用检查

不需要这些提示词。它最少只需跟踪三个文件：带 ID 的需求、指明所构建需求的任务，以及说明哪些任务已经构建的清单。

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

把 [`trace-check.py`](scripts/trace-check.py) 复制到项目里，带 `--accept` 运行一次，然后提交 `trace-lock.json`。此后，把 CSV 改成 XLSX 会导致失败，直到有人重新读过 RFC-001 并用 `--accept RFC-001:FR-1` 接受。

它需要以下内容，缺少时会告诉你：以 `FR-`、`NFR-`、`REQ-` 或 `US-` 编号的需求（`REQ-AUTH-001` 和 `FR-2.1` 也可以）；每个任务要写明它构建的需求（或 `none`），并有一个 `## Acceptance criteria` 小节，如果测试需要指名某条标准，就给标准编号；以及一个 Status。它不认识的 Status 视为已构建。验收标准小节中没有编号的文字也会被跟踪，名称为 `rest`。如果某个已构建的任务无法跟踪，检查就会失败；悄悄通过会看起来像是认可。如果你的文档和这种格式毫不相像，换一个工具会比硬改文档更快。

### 在 CI 中使用

```yaml
# .github/workflows/spec.yml
on: pull_request
jobs:
  spec:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: nurettincoban/ai-prd-workflow@v3.3.0   # 或固定到某个提交
```

改了需求却忘了其余部分的 pull request 会失败。删除锁文件或其中条目的 pull request 同样会失败。代理可以不重新阅读就接受，这一点任何脚本都无法分辨。所以作业摘要会列出该 pull request 接受了哪些内容，新旧文字并排，放在人能看到的地方：

```
Accepted since main. Whoever reviews this should agree that each was reread:
NOTE  FR-3, accepted for CLI-3, F8, NAME-2
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
```

- **先提交 `trace-lock.json`。** 没有它，检查仍能发现失效的引用，但发现不了改写，并会如实说明。有了它之后，新增文档或完成任务却没有记录的 pull request 也会失败，和任何锁文件一样。
- **它只守护 pull request。** 直接 push 可以在无人察觉的情况下替换锁文件，所以请保护分支。
- **文档在子文件夹里？** 在 `with:` 下设置 `path: docs`，并设置 `tests: tests`（相对于仓库根目录），让它能找到标注。
- **两个分支都新增了工作时，通常会在锁文件上冲突。** 照常合并，然后不带 ID 运行 `--accept`：它会合并双方的记录，不接受任何新内容。

## 与其他工具比较

以下是各工具自己的文档在 2026 年 12 月的说法：

| | 检查文档之间是否一致 | 能发现代码构建之后需求被改写 | 无需模型即可在 CI 中运行 |
|---|---|---|---|
| [Spec Kit](https://github.com/github/spec-kit) | 是：[`/speckit-analyze`](https://github.com/github/spec-kit/blob/main/templates/commands/analyze.md)，一个代理命令 | 代理命令 [`/speckit-converge`](https://github.com/github/spec-kit/blob/main/templates/commands/converge.md) 将代码与当前的规格比较；"does **not** track changes" | 未说明 |
| [Kiro](https://kiro.dev/docs/specs/best-practices/) | 没有检查：你要求它更新设计，然后同步任务 | 不会自动发现 | 未说明 |
| 对规格设置 CODEOWNERS 规则的 `git diff` | 否 | 有人会看到这次修改；但没有什么指出哪些内容建立在它之上，合并后也没有任何事项保持待处理 | 是 |
| [Coherence](https://github.com/fireharp/coherence)、[spec-drift](https://docs.rs/crate/spec-drift/0.2.0) | 代码对照文档：链接、符号、命令、示例 | 不针对单条需求 | 是 |
| [OpenFastTrace](https://github.com/itsallcode/openfasttrace/blob/main/doc/user_guide.md) | 是，按 ID，一直到源代码中的标注 | 是，前提是作者手动提升修订号 | 是 |
| [Doorstop](https://github.com/doorstop-dev/doorstop/blob/develop/docs/cli/validation.md) | 是，按 ID，适用于每条需求单独成文件的情况 | 是：同样的思路，为需要认证的软件而做。[Requiem](https://danieleades.github.io/requiem/maintaining/fingerprints.html) 是同类工具中较新的一个 | 是 |
| **本工具** | 是，按 ID | **是，精确到每条需求和每条标准；并指出需要重读的已构建任务和带标注的测试** | **是** |

Spec Kit 和 Kiro 的使用范围广得多，而且 Kiro 内置在编辑器中。如果你想要一个善于做计划的代理，并且构建之后从不修改规格，就用它们。本检查不读取 Spec Kit 的 `specs/` 文件夹；文档必须像上面那三个文件的样子。如果你为审计编写需求，或者不介意每条需求一个文件，就用 Doorstop。本工具面向介于两者之间的情况：几个普通的 markdown 文件，代理据此构建，并且它们不断变化。

## 实证与局限

- **这项检查能正确读取两个较大的示例项目。** 这两个项目中，有 521 行被其他内容当作依据。[`measure-drift.py`](scripts/measure-drift.py) 逐一改写这些行，521 处全部被标记。只调整格式则一处也不标记。CI 在每次 push 时重复这一过程。[`fuzz-trace-check.py`](scripts/fuzz-trace-check.py) 对以多种写法生成的小项目做同样的事。两者都说明解析器能读懂这类文档，并不说明真实项目偏离的频率。
- **它不会让代理更善于发现偏离。** 在 [18 次运行](evals/README.md#does-the-drift-check-help-an-agent)中，被要求查找的代理无论有没有它都找到了改动过的需求。在两个项目中的一个上，使用它的三次运行里有两次表现更差，找到 8 处中的 7 处，而不使用时是 8 处中的 8 处，原因是它们相信了它的沉默。
- **评审类提示词并不胜过普通代理。** [我们的评测运行](evals/README.md#results)在评审 PRD 和保持 ID 上没有发现差异，在发现跨文档矛盾上有一点小差异：各运行三次，0.81 对 0.71。该运行使用的是 3.2.0 版本；覆盖偏离检查的用例[尚未运行](evals/#running-it)。
- **[todo-cli](examples/todo-cli/)** 是一个十行的想法，由 Claude Sonnet 5.5 一路做到经过评审的代码和 91 个测试，过程中没有人回答它的问题。为一个 504 行的程序写 56 条规则，流程过重，而且这个示例早于按项目规模调整的功能。
- **[cronnext](examples/cronnext/)** 是用当前提示词做的一次较小的运行，275 行代码和 37 个测试，其中一条需求确实在代码构建之后发生了变化。它展示了检查给出了什么信息，以及随后发生了什么。
- **[url-shortener](examples/url-shortener/)** 包含一份看似完成的规格、其中的问题，以及各命令据此制定的计划：12 个 RFC，没有代码。
- **一份来自某个私有库的[实地报告](docs/field-report.md)**，你无法核实。

## 安装提示词

没有它们，检查照样能用。它们替你编写文档。在 Claude Code 中，安装插件：

```
/plugin marketplace add nurettincoban/ai-prd-workflow
/plugin install prd-workflow@ai-prd-workflow
```

> [!IMPORTANT]
> 现在请重启 Claude Code。正在运行的会话看不到新安装的技能，第一个命令会报 `Unknown skill`——看起来像是安装失败，其实只是会话过期了。

然后开始访谈，并评审结果：

```
/prd-workflow:create-prd
/prd-workflow:verify-prd
```

<details>
<summary><b>Codex、GitHub Copilot、Cursor、Gemini CLI、OpenCode、Devin 或任意聊天助手</b></summary>

把技能（skills）安装到你的项目中：

```bash
cd your-project
curl -fsSL https://raw.githubusercontent.com/nurettincoban/ai-prd-workflow/main/install.sh | bash -s -- .
```

出于同样的原因，安装后请重启你的工具。在 Codex 中，用 `$create-prd` 代替 `/create-prd`。在聊天助手（ChatGPT、Claude.ai 等）中，从[命令表](#命令一览)中复制一个提示词，粘贴进去即可。

</details>

完整的流程如下，使用的是 `install.sh` 给命令起的短名称。使用插件时，每个命令都带有前缀：`/prd-workflow:extract-features`。

```
/create-prd          # 访谈 → PRD.md（已有代码？改用 /document-existing）
/verify-prd          # 找出缺口和矛盾 → 改进后的 PRD.md + PRD-REVIEW.md
/extract-features    # → FEATURES.md
/generate-rules      # → RULES.md
/generate-rfcs       # → RFCs/ + RFCS.md，按依赖顺序排列
/test-strategy       # → TEST-STRATEGY.md，在编写任何测试之前
/implement-rfc 001   # 计划 → 你批准 → 编码 → 证明它能工作
/review-rfc 001      # 在全新上下文中评审 → reviews/REVIEW-RFC-001.md
```

不确定下一步做什么时，运行 `/workflow-status`；需求变更时，运行 `/manage-changes`。

**并非每个项目都需要每一步。** 访谈会记录项目的规模，后续命令会按这个规模调整。要给已有的代码添加一个功能，先运行一次 `/document-existing`，然后运行 `/manage-changes`、`/generate-rfcs` 和 `/implement-rfc`。如果你已经有规格，从 `/verify-prd` 开始。

## 命令一览

| 命令 | 作用 | 写入 | 提示词 |
|---|---|---|---|
| `/create-prd` | 就你的想法进行访谈，每次只问几个问题 | `PRD.md` | [查看](interactive-prd-creation-prompt.md) |
| `/document-existing` | 阅读现有代码库，再询问代码本身无法回答的问题 | `PRD.md`、`FEATURES.md`、`RULES.md` | [查看](document-existing-prompt.md) |
| `/verify-prd` | 找出缺口、矛盾，以及按原文无法实现的说法 | `PRD.md`、`PRD-REVIEW.md` | [查看](prd-comprehensive-verification-prompt.md) |
| `/extract-features` | 把需求整理成带永久 ID 和 MoSCoW 优先级的功能 | `FEATURES.md` | [查看](prd-to-features-prompt.md) |
| `/generate-rules` | 制定代理必须遵守的规范，依赖版本均对照包注册表核实 | `RULES.md` | [查看](prd-to-rules-prompt.md) |
| `/generate-rfcs` | 把工作拆成按依赖排序的小型 RFC，再让一位全新读者逐个检查缺口 | `RFCs/`、`RFCS.md` | [查看](prd-to-rfcs-prompt.md) |
| `/test-strategy` | 在编写测试之前，为每个 RFC 规划测试 | `TEST-STRATEGY.md` | [查看](testing-strategy-prompt.md) |
| `/implement-rfc <id>` | 先做计划并等待你批准，再写代码，然后运行构建和测试，逐条证明验收标准 | 代码、RFC 状态 | [查看](implementation-prompt-template.md) |
| `/review-rfc <id>` | 在全新上下文中，对照 RFC、规则和测试计划评审代码 | `reviews/`、RFC 状态 | [查看](code-review-prompt.md) |
| `/manage-changes` | 对照过去的决策和规则检查一项变更，再同步更新所有受影响的文档 | `changes/`、受影响的文档 | [查看](prd-change-management-prompt.md) |
| `/workflow-status` | 报告哪些已完成、哪些已偏离，以及下一步做什么 | — | [查看](workflow-status-prompt.md) |

`/implement-rfc` 给出计划后会停下来等你，`/review-rfc` 不会评审在同一个对话中写出的代码。文件之间有冲突时，`PRD.md` 优先于 `FEATURES.md`，其次是 `RULES.md`，最后是 RFC。命令会说明遵循了哪个文件，并标记另一个文件待修正。

## 安装选项

`install.sh` 会把技能放到各个工具查找它们的位置：

| 工具 | 目录 | 运行命令 |
|---|---|---|
| Claude Code | `.claude/skills/`，或插件 | `/create-prd`（插件：`/prd-workflow:create-prd`） |
| GitHub Copilot（VS Code、CLI） | `.agents/skills/` | `/create-prd` |
| Cursor | `.agents/skills/` | `/create-prd`，从 `/` 菜单中选择 |
| Gemini CLI | `.agents/skills/` | `/create-prd` |
| OpenCode | `.agents/skills/` | `/create-prd` |
| Devin | `.agents/skills/` | `/create-prd` |
| Codex | `.agents/skills/` | `$create-prd`，或从 `/skills` 中选择 |

在本仓库的克隆中：

```bash
./install.sh /path/to/your/project            # 两个目录都安装（默认）
./install.sh /path/to/your/project --claude   # 仅 Claude Code
./install.sh /path/to/your/project --agents   # 仅其他工具
```

- `install.sh` 永远不会覆盖你修改过的 `SKILL.md`；`--force` 会先保存备份再替换。随附的 `scripts/` 始终跟随发布版本，因为旧的 `trace-check.py` 读不了较新的锁文件。
- `--ref <tag>` 安装指定的[标签版本](https://github.com/nurettincoban/ai-prd-workflow/tags)（检查需要 v3.3.0 或更高版本）；在 curl 那一行中，把 `main` 替换为同一个标签：`…/ai-prd-workflow/<tag>/install.sh | bash -s -- . --ref <tag>`。
- 从 v2 升级？加上 `--remove-legacy`，旧的命令文件会被移到备份目录。
- 需要 `bash`，以及用于可追溯性检查的 `python3`。这些命令会写入 markdown 文件、`RFCs/`、`reviews/`、`changes/` 和 `cold-reads/` 文件夹，以及项目根目录下的 `trace-lock.json`；请把它们和代码一起提交。要卸载，删除 `install.sh` 创建的技能文件夹即可。
- 更喜欢复制粘贴？`./copy-prompt.sh --list` 列出所有提示词，`./copy-prompt.sh <file>` 把其中一个复制到剪贴板。

## 参与贡献

请参阅 [CONTRIBUTING.md](CONTRIBUTING.md)。根目录下的提示词文件是来源，其他内容都由它们生成或据此检查。感谢 [Anthropic](https://www.anthropic.com) 将本项目纳入其开源计划。

MIT，参见 [LICENSE](LICENSE)。
