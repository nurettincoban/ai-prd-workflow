<div align="center">

<a href="https://nurettincoban.github.io/ai-prd-workflow/"><img src=".github/social-preview.png" width="820" alt="AI PRD Workflow：在代理动手之前，先决定要构建什么"></a>

# 📋 AI PRD Workflow

**想法或现有代码 → 经过验证的 PRD → 功能 → 规则 → 有序的 RFC → 经过评审和测试的代码**

[![CI](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml/badge.svg)](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/nurettincoban/ai-prd-workflow?style=flat&color=orange)](https://github.com/nurettincoban/ai-prd-workflow/stargazers)
[![Claude Code](https://img.shields.io/badge/Claude_Code-plugin-d97757)](#快速开始)
[![Agent Skills](https://img.shields.io/badge/Agent_Skills-Codex%20%C2%B7%20Copilot%20%C2%B7%20Cursor%20%C2%B7%20Gemini%20%C2%B7%20OpenCode%20%C2%B7%20Devin-555555)](#安装选项)

**[🌐 网站](https://nurettincoban.github.io/ai-prd-workflow/)** · **[看一次真实运行](#一次运行的产出)** · **[快速开始](#快速开始)** · **[工作原理](#工作原理)** · **[为什么](#为什么选择这个工作流)** · **[实证](#实证)** · **[安装选项](#安装选项)**

[English](README.md) · 简体中文 · [Türkçe](README.tr.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md)

</div>

> [!NOTE]
> 本译文可能落后于英文版 README；如有出入，以[英文版](README.md)为准。

---

AI 编程代理很擅长写代码，却不太擅长决定该做什么、记住昨天做过的决定，以及发现两份文档之间的矛盾。这个工作流负责的正是这一部分：它把一个想法（或一个已经存在的代码库）变成经过评审的产品规格（PRD）、带优先级的功能清单、项目规则，以及按依赖顺序排列的小型实现规格（RFC），然后逐个实现并评审。

每一步都会写出一个 markdown 文件，供下一步读取，因此决策不会随着聊天会话结束而丢失；还有一个脚本会检查这些文件之间是否仍然一致。无需学习 CLI，无需引入框架，没有厂商锁定：这些命令只是普通的提示词，以技能（skills）的形式安装到 Claude Code、Codex、Copilot、Cursor、Gemini CLI、OpenCode 和 Devin 中。

## 代码写完之后，规格又变了

有人改了 PRD 里的一行：把已完成的任务再次标记为完成，以前没问题，现在算错误。什么都没有坏：所有 ID 依然有效，测试依然通过，而代码的行为已经和规格相反。下一个代理先打开哪个文件，就相信哪个文件。

这件事靠提示词解决不了，所以交给脚本。`trace-check.py` 会把每份文档当初依据的文字记录在 `trace-lock.json` 里，这个文件需要提交到仓库。文字一旦改动，建立在旧文字之上的内容都会检查失败，直到有人重新读过：

```
FAIL  FR-3 was reworded after CLI-3, F8 were written against it -- reread, fix what no longer holds, then --accept CLI-3:FR-3 F8:FR-3
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
        built on those: CODE-003, RFC-003, TESTS-003
```

`CODE-003` 指根据 RFC-003 写出的代码。如果测试标注了它所证明的验收标准（`RFC-003#7`），标准改动时还会列出需要重新检查的测试。可以在已完成的示例上试一试，只需要 Python，不需要模型，也不需要 API 密钥：

```bash
git clone https://github.com/nurettincoban/ai-prd-workflow.git
cp -r ai-prd-workflow/examples/todo-cli td && cd td
python3 ../ai-prd-workflow/scripts/trace-check.py . --accept    # 记录项目当前的状态
sed -i.bak 's/It is not an error to mark/It is an error to mark/' PRD.md
python3 ../ai-prd-workflow/scripts/trace-check.py .             # 查看这次改动影响到哪里
```

第二次运行还会报告一个并非我们埋下的问题：示例的测试计划漏掉了 RFC-006 的一条标准。

- **在代理中：** 各命令会运行这项检查、记录自己写下的内容，并被要求只有在重新读过之后才接受改动。`--impact FR-3` 会在你修改某条需求*之前*列出所有依赖它的内容，`/manage-changes` 就从这份清单开始。
- **在 CI 中：** 只需一步，就能让只改了规格、忘了其余部分的 pull request 失败。

```yaml
# .github/workflows/spec.yml
on: pull_request
jobs:
  spec:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: nurettincoban/ai-prd-workflow@main   # 或固定到某个提交
```

这个想法来自安全关键软件所用的需求管理工具，在那里叫 *suspect link*（[Doorstop](https://doorstop.readthedocs.io/en/v3.1/cli/validation.html) 就有）。脚本只能看出文字变了，看不出这个改动是否重要：这一点仍由你或你的代理判断。

## 一次运行的产出

我们拿了一个小型短链接服务的规格，它是由我们自己的 v2.0 提示词生成的，看起来已经完成。我们对它运行了这些命令，在任何代码出现之前，它们发现的问题中有这三件：

| 原来的内容 | 工作流做了什么 |
|---|---|
| "通过 HTTP 301 将短链接重定向到原始 URL" | `/verify-prd`：浏览器会缓存 301，所以重复点击永远不会被统计，已删除的链接也会继续重定向。修正后的规格改用 302 重定向，[RFC-003](examples/url-shortener/after/RFCs/RFC-003-Redirect-and-Click-Recording.md) 会测试"绝不返回 301"。 |
| 没有用户账户，而任何人都可以"删除短链接" | `/verify-prd`：任何人都能删除任何人的链接。当时没有人可以拍板，所以它把建议的修复写成一个标注为 **(assumption)**（假设）的开放问题，而不是一项决定。 |
| [RFC-002](examples/url-shortener/before/RFCs/RFC-002-Click-Analytics.md) 声称覆盖功能 F5、F6 和 F11 | `/workflow-status`：它的验收标准只测试了 API，所以这些功能所要求的分析页面和图表，没有任何东西促使人去构建。每个 ID 都被引用了，所以脚本发现不了这个问题。 |

我们人工列出的问题，**10 个中的 10 个**都被 `/verify-prd` 找到，而它从未看过这份清单。（一个普通代理被要求评审同一份 PRD 时也找到了：[评测结果](evals/README.md#results)。）跨文档问题中，当前版本的 `/workflow-status` 在三次运行中每次都找到了 **13 个中的 11 个**，并经过盲评。3.1.0 版提示词分别找到 8、9 和 8 个，而新增的检查正是针对它在这份计划上漏掉的内容编写的，所以请把它当作[回归检查](examples/url-shortener/workflow-status-reruns/GRADING.md)，而不是留出集（held-out）得分。**12 个 RFC** 和 **203 个计划测试**由 3.1.0 版命令生成，每个 RFC 都由第二个模型在没有任何背景的情况下通读一遍（冷读），这些读者是手动启动的。在 Claude Opus 5.5 上大约花了一小时的代理时间，没有人回答这些命令提出的问题。**[浏览完整的运行记录 →](examples/url-shortener/)**

## 快速开始

在 Claude Code 中，安装插件：

```
/plugin marketplace add nurettincoban/ai-prd-workflow
/plugin install prd-workflow@ai-prd-workflow
```

> [!IMPORTANT]
> 现在请重启 Claude Code。正在运行的会话看不到新安装的技能，第一个命令会报 `Unknown skill`——看起来像是安装失败，其实只是会话过期了。

然后开始访谈。它大约需要十分钟，再过几分钟，`/verify-prd` 就会告诉你这个工作流是否适合你：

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

出于同样的原因，安装后请重启你的工具。在 Codex 中，用 `$create-prd` 代替 `/create-prd`。在聊天助手（ChatGPT、Claude.ai 等）中，从[命令表](#工作原理)中复制一个提示词，粘贴进去即可。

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

**并非每个项目都需要每一步。** 访谈会记录项目的规模，编写文档的命令都被告知要按这个规模调整：周末小工具大约十条规则和一到三个 RFC。目前还没有示例展示这一点：todo-cli 那次运行的规则和 RFC 是在这项改动之前写的，它展示的是没有这项改动时的情况（478 行代码对应 56 条规则）。如果只是要给已有的代码库添加一个功能，先运行一次 `/document-existing`，然后用 `/manage-changes` 处理这个功能，再运行 `/generate-rfcs`（它会扩展现有计划）和 `/implement-rfc`。如果 RFC 的验收标准已经说明了如何测试，`/test-strategy` 可以省略。

**或者在示例上试试。** `before/` 文件夹看起来很完整，其实并不。先复制一份，让原件留作对照：

```bash
git clone https://github.com/nurettincoban/ai-prd-workflow.git
cp -r ai-prd-workflow/examples/url-shortener/before linksnip
ai-prd-workflow/install.sh linksnip
```

在你的 AI 工具中打开 `linksnip`，运行 `/workflow-status` 或 `/verify-prd`（`install.sh` 安装的是项目级技能，所以没有前缀），再把结果和[我们人工找到的问题](examples/url-shortener/README.md)以及[我们的运行](examples/url-shortener/after/)产出的内容对比一下。

## 工作原理

```mermaid
flowchart TB
    subgraph define ["1 · 定义要做什么"]
        direction LR
        idea([💡 新想法]) --> create["/create-prd"] --> verify["/verify-prd"]
        code([🗂️ 现有代码]) --> document["/document-existing"] --> verify
    end
    subgraph plan ["2 · 规划怎么做"]
        direction LR
        features["/extract-features"] --> rules["/generate-rules"] --> rfcs["/generate-rfcs"] --> tests["/test-strategy"]
    end
    subgraph build ["3 · 逐个 RFC 构建"]
        direction LR
        implement["/implement-rfc"] --> review["/review-rfc"]
        review -.->|下一个 RFC| implement
    end
    subgraph anytime ["随时可用"]
        direction LR
        changes["/manage-changes"] ~~~ status["/workflow-status"]
    end
    define --> plan --> build
    build ~~~ anytime
```

| 命令 | 作用 | 写入 | 提示词 |
|---|---|---|---|
| `/create-prd` | 就你的想法进行访谈，每次只问几个问题 | `PRD.md` | [查看](interactive-prd-creation-prompt.md) |
| `/document-existing` | 阅读现有代码库，再询问代码本身无法回答的问题 | `PRD.md`、`FEATURES.md`、`RULES.md` | [查看](document-existing-prompt.md) |
| `/verify-prd` | 找出缺口、矛盾，以及按原文无法实现的要求 | `PRD.md`、`PRD-REVIEW.md` | [查看](prd-comprehensive-verification-prompt.md) |
| `/extract-features` | 把需求整理成带永久 ID 和 MoSCoW 优先级的功能 | `FEATURES.md` | [查看](prd-to-features-prompt.md) |
| `/generate-rules` | 制定代理必须遵守的规范，依赖版本均对照包注册表核实 | `RULES.md` | [查看](prd-to-rules-prompt.md) |
| `/generate-rfcs` | 把工作拆成按依赖排序的小型 RFC，并让一位"全新读者"逐个检查缺口 | `RFCs/`、`RFCS.md` | [查看](prd-to-rfcs-prompt.md) |
| `/test-strategy` | 在编写测试之前，为每个 RFC 规划测试 | `TEST-STRATEGY.md` | [查看](testing-strategy-prompt.md) |
| `/implement-rfc <id>` | 先做计划并等待你批准，再写代码，然后运行构建和测试，逐条证明验收标准 | 代码、RFC 状态 | [查看](implementation-prompt-template.md) |
| `/review-rfc <id>` | 在全新上下文中，对照 RFC、规则和测试计划评审代码 | `reviews/` | [查看](code-review-prompt.md) |
| `/manage-changes` | 对照过去的决策和规则检查一项变更，再同步更新所有受影响的文件 | `changes/` | [查看](prd-change-management-prompt.md) |
| `/workflow-status` | 报告哪些已完成、哪些已偏离，以及下一步做什么 | — | [查看](workflow-status-prompt.md) |

支撑这个工作流的几条规则：

- **先计划，再批准，最后编码。** `/implement-rfc` 给出计划后会停下来等你。
- **用新的眼光评审。** `/review-rfc` 不会评审在同一个对话中写出的代码；在 Claude Code 中，它会自动在独立的上下文里运行。
- **ID 永不改变。** 需求、功能、规则和 RFC 通过 ID 互相引用。一旦引用断开，或某个 Must-have 功能没有对应的 RFC，[`scripts/trace-check.py`](scripts/trace-check.py) 就会报错——各个命令会替你运行它。
- **文件之间有冲突时，** `PRD.md` 优先于 `FEATURES.md`，其次是 `RULES.md`，最后是 RFC。命令会说明遵循了哪个文件，并标记另一个文件待修正。

## 为什么选择这个工作流

你的编程代理很可能已经有计划模式（plan mode）。计划模式规划的是单个任务，而这个工作流规划的是整个产品：

| 内置计划模式 | 这个工作流 |
|---|---|
| 规划一个任务："这个怎么实现？" | 规划产品：我们在做什么、为谁做、哪些不在范围内？ |
| 计划随会话结束而消失 | PRD、功能、规则和 RFC 一直保留——跨会话、跨模型、跨工具、跨团队成员 |
| 按字面接受你的请求 | 先对你进行访谈，让决策在任何代码出现之前就写下来 |
| 凭"看起来没问题"评审代码 | 对照书面验收标准评审，并交叉检查各个文件 |

两者可以配合使用：`/generate-rfcs` 决定下一块工作是什么，`/implement-rfc` 再把一个小而明确的任务交给代理的计划器。

**适合**：持续数周的项目，以及任何你用 AI 认真构建的东西——在这些场景里，范围蔓延和被遗忘的决策比代码质量更伤人。**不适合**：一行代码的修复。

如果你了解规范驱动开发（spec-driven development，例如 GitHub Spec Kit、Amazon Kiro），这里是同样的理念：以 RFC 为工作单元，不需要引入任何 CLI 或框架，还有一个脚本会把各文档相互核对。它自 [2025 年 3 月](https://github.com/nurettincoban/ai-prd-workflow/commit/0993e28)起就采用 RFC 驱动。

## 实证

本节中凡是你能核实的内容，都可以在这里核实：

- **[url-shortener 示例](examples/url-shortener/)**：v2.0 规格、我们人工在其中找到的问题，以及用 3.1.0 版命令对它完整运行的一次结果（此后提示词已有变化，示例中有说明）。在全新上下文中运行、从未看过我们清单的命令，找出了 10 个 PRD 问题中的全部 10 个（`/verify-prd`），以及在三次 `/workflow-status` 运行中每次都找出 13 个跨文档问题中的 11 个，还发现了好几个我们漏掉的问题。由第二个模型进行的冷读（在本示例中是手动运行的）找出了 150 多处生成的 RFC 会让实现者不得不靠猜的地方；[报告](examples/url-shortener/cold-reads/)也在那里。除了那三次 `/workflow-status` 运行，这些都是单个模型的单次运行。
- **[todo-cli 示例](examples/todo-cli/)**：一个十行的终端待办清单想法，一路做到经过评审的代码和 91 个通过的测试，每一步都在 Claude Sonnet 5.5 上运行，过程中没有人回答问题。它展示了评审打回了什么以及原因、这次运行替用户做出的那一项决定，以及一位外部批评者的 bug 报告如何走完 `/manage-changes`：这些 bug 被退回到各自的 RFC，而关于 `td` 应该做什么的四项变更则等待用户决定。
- **[评测套件](evals/)**：在启用和不启用该工作流的两种情况下运行同样的检查，用的是你自己的账户，所以你可以亲自测量差异。它评分的是那 10 个 PRD 问题，以及 13 个跨文档问题中的 7 个，也就是正则表达式能够可靠识别的那些。[我们的运行](evals/README.md#results)在 PRD 评审和保持 ID 稳定这两项上没有发现差异，因为普通代理做得一样好；在跨文档检查上发现了一点小差异，三次运行的平均得分为 0.81 对 0.71。

<p align="center">
  <img src=".github/demo-workflow-status.svg" width="860" alt="/workflow-status 审查 v2.0 示例：可追溯性检查失败，因为 F7 没有对应的 RFC 且缺少 RFCS.md；随后交叉阅读各文档，发现 20 处不一致，例如没有任何 RFC 实现界面，以及 HTTP 301 缓存导致点击统计失真">
</p>
<p align="center"><sub>对 v2.0 示例真实运行 <code>/workflow-status</code> 的精简回放。<a href="examples/url-shortener/workflow-status-on-before.md">完整报告</a></sub></p>

每一步都从不同的角度审视项目，每一步都能发现其他步骤发现不了的问题。我们在用该工作流从头到尾构建一个 TypeScript 库时看到了这一点。那个库没有公开，所以请把下表当作实地报告，而不是证明：

| 步骤 | 发现了什么 | 为什么只有这一步能发现 |
|---|---|---|
| `/verify-prd` | 一个函数违背了 PRD 自己定义的约定；未指定的颜色空间；一个隐藏的渲染依赖 | 它把规范和参考实现做了比对 |
| RFC 的边界情况 | 锁定的 TypeScript 版本会让构建失败；一个克隆别名（aliasing）bug | 它在推理尚不存在的代码 |
| `/review-rfc` | 错误路径上的几何体泄漏；未校验的 `NaN` 输入 | 当时 17 条验收标准已经全部通过 |
| `/test-strategy` | 从未检查法线是否为有限值，于是退化几何体渲染成黑色，而所有测试都通过了 | 它问的是"应该有哪些测试"，而不是"现在有哪些测试" |
| `/workflow-status` | 两个必需的文件从未创建，而对应的 RFC 却被报告为已完成 | 它把声明和磁盘上的文件逐一核对 |
| 来自 RFC 的 CI | peer 依赖的版本范围写错了：测试在三个已发布版本上失败 | 它在每个版本上都实际运行了测试 |
| 全新读者检查 | 一个自相矛盾的 RFC；一条只能靠运气才能通过的验收标准 | 作者自己反复读过，却都没看出来 |

最惊人的一个结果：在任何代码出现之前，某个 RFC 的边界情况一节就预测到一个构建插件还不支持 TypeScript 7，并写明了回退版本。后来果然如此。类型检查一直是通过的，只有真正运行构建才暴露了这个问题。

ID 也守住了。项目进行到一半 PRD 发生变化时，一个全新的代理重新运行了 `/extract-features`，把新功能追加到末尾而不是重新编号——没有人告诉它这样做，原因是各个 RFC 都按编号引用功能。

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

- `install.sh` 永远不会覆盖你修改过的技能；`--force` 会先保存备份再替换。
- `--ref <tag>` 安装指定的[标签版本](https://github.com/nurettincoban/ai-prd-workflow/tags)；在 curl 那一行中，把 `main` 替换为同一个标签：`…/ai-prd-workflow/<tag>/install.sh | bash -s -- . --ref <tag>`。
- 从 v2 升级？加上 `--remove-legacy`，旧的命令文件会被移到备份目录。
- 需要 `bash`，以及用于可追溯性检查的 `python3`。这些命令会在项目根目录写入 `PRD.md`、`FEATURES.md`、`RULES.md`、`RFCS.md`、`RFCs/` 和 `reviews/`；请把它们和代码一起提交。要卸载，删除 `install.sh` 创建的技能文件夹即可。
- 更喜欢复制粘贴？`./copy-prompt.sh --list` 列出所有提示词，`./copy-prompt.sh <file>` 把其中一个复制到剪贴板。

## 使用技巧

- **认真回答问题。** 访谈类命令最适合用你真实的决定，而不是代理的猜测。
- **进入下一步之前先读一遍文件。** 修改 PRD 只要几分钟；修改基于错误 PRD 写出的代码要花好几天。
- **让规则留在上下文中。** 在代理的配置文件（`CLAUDE.md`、`AGENTS.md` 或 `.cursor/rules/`）中引用 `RULES.md`，`/generate-rules` 会建议具体做法。
- **能并行就并行。** 一个 RFC 只要其声明的前置 RFC 完成就可以开始；一个人开发时，按编号顺序进行即可。

## 参与贡献

请参阅 [CONTRIBUTING.md](CONTRIBUTING.md)。根目录下的提示词文件是唯一来源，其他内容都由它们生成或据此检查。

## 致谢

感谢 [Anthropic](https://www.anthropic.com) 对本项目的支持，并将其纳入开源计划。

## 许可证

MIT —— 参见 [LICENSE](LICENSE)。

---

<p align="center">如果这个工作流让你免于构建错误的东西，点个 ⭐ 能让更多人发现它。</p>
