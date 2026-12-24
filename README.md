<div align="center">

<a href="https://nurettincoban.github.io/ai-prd-workflow/"><img src=".github/social-preview.png" width="820" alt="AI PRD Workflow, a lockfile for your spec: the check fails because requirement FR-3 was reworded after a rule, a feature and the code were written against it"></a>

# AI PRD Workflow

**A lockfile for your spec. One Python script fails CI when a requirement is reworded after something was built on it.<br>Plus the prompts that write such a spec with your agent.**

[![CI](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml/badge.svg)](https://github.com/nurettincoban/ai-prd-workflow/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/nurettincoban/ai-prd-workflow?style=flat&color=orange)](https://github.com/nurettincoban/ai-prd-workflow/stargazers)

**[Use it on your own spec](#use-the-check-on-documents-you-wrote-yourself)** · **[Add it to CI](#in-ci)** · **[Install the prompts](#install-the-prompts)** · **[A full run](examples/cronnext/)** · **[Compared with Spec Kit and others](#compared-with)** · **[Evidence and limits](#evidence-and-limits)**

English · [简体中文](README.zh-CN.md) · [Türkçe](README.tr.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md)

</div>

Your agent built the code from the requirements. Then someone changed one sentence in the requirements. Every link still resolves, the tests still pass, and the code now does the opposite of what the spec says. The next agent believes whichever file it opens first.

This repository fails the build until someone has reread what was built on that sentence:

```
FAIL  FR-3 in PRD.md was reworded after CLI-3 (rule), F8 (feature), NAME-2 (rule) were written against it
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
        built on those: RFC-002 with its test plan and code, RFC-003 with its test plan and code, RFC-004 with its test plan and code
        reread each, fix what no longer holds, then: --accept CLI-3:FR-3 F8:FR-3 NAME-2:FR-3
```

Try it now. It needs Python and nothing else: no install, no model, no API key.

```bash
git clone https://github.com/nurettincoban/ai-prd-workflow.git
cp -r ai-prd-workflow/examples/todo-cli td && cd td
python3 ../ai-prd-workflow/scripts/trace-check.py . --accept    # record the project as it stands
sed -i.bak 's/It is not an error to mark/It is an error to mark/' PRD.md
python3 ../ai-prd-workflow/scripts/trace-check.py .             # see what the edit reached
```

It prints two failures. The first is one nobody planted: the example's test plan missed a criterion. The second is your edit, as shown above.

No spec yet? [Start with the prompts](#install-the-prompts); the check comes with them.

**What you get**

- **One script and a GitHub Action.** [`trace-check.py`](scripts/trace-check.py) checks that the planning documents agree with each other, and that none was reworded after something was built on it. Standard library only, no tokens, the same answer every time.
- **Eleven plain-markdown prompts**, installed as skills for Claude Code, Codex, Copilot, Cursor, Gemini CLI, OpenCode and Devin. They take an idea, or a codebase you already have, to requirements (`PRD.md`, a product requirements document), features, rules, RFCs (one short spec per piece of work), code and a review, and give everything the permanent IDs that the script checks.

**What it is not:** a smarter reviewer. In [our own runs](evals/README.md), a plain agent asked to review a spec, or to look for drift, did as well as one with these prompts. The prompts are worth installing for one thing: they write documents with stable IDs, which the check needs. The check is worth it because it runs when nobody thinks to ask.

## How the check works

`trace-check.py --accept` writes `trace-lock.json`, which you commit. It holds the wording of every requirement, rule, feature and acceptance criterion that something else was written against. When one changes, everything written against the old wording fails until someone has reread it and accepted the new one, item by item. Formatting does not count as a change, nor do table columns whose name says that they track work, such as Status, Owner, Release or Tested ([the full list](CONTRIBUTING.md#what-the-check-ignores)); a Notes column does count.

- **It follows the change down to the tests.** Tag a test with the criterion it proves (`RFC-003#7`), and a reworded criterion names the test files to revisit. (The todo-cli example predates these tags, so the run above stops at the test plan.)
- **Ask before you edit.** `--impact FR-3` lists everything that rests on a requirement.
- **It checks the ordinary things too.** Citations of IDs that do not exist, Must-have features no RFC covers, RFCs that depend on later ones, criteria without a planned test, an RFC marked Reviewed whose last review failed.

**What it cannot see.** It compares wording, not meaning: you or your agent decide whether a change matters. It does not read your code either. It takes "built" from the Status in `RFCS.md`, and knows a test only by its tag. The idea comes from requirements tools for safety-critical software, such as [Doorstop](https://doorstop.readthedocs.io/), which call it a *suspect link*.

### Use the check on documents you wrote yourself

You do not need the prompts. The least it can follow is three files: requirements with IDs, a task that names the requirements it builds, and a list that says which tasks are built.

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

Copy [`trace-check.py`](scripts/trace-check.py) into the project, run it with `--accept` once, and commit `trace-lock.json`. From then on, changing CSV to XLSX fails until someone has reread RFC-001 and accepted it with `--accept RFC-001:FR-1`.

What it needs, and says when it is missing: requirements numbered `FR-`, `NFR-`, `REQ-` or `US-` (`REQ-AUTH-001` and `FR-2.1` work too); for each task the requirements it builds (or `none`) and an `## Acceptance criteria` section, numbered if a test should be able to name one; and a Status. A Status it does not know counts as built. Text in the criteria section that has no number is followed as well, under the name `rest`. If a built task cannot be followed, the check fails; a silent pass would look like approval. If your documents look nothing like this, it is quicker to use another tool than to bend them.

### In CI

```yaml
# .github/workflows/spec.yml
on: pull_request
jobs:
  spec:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: nurettincoban/ai-prd-workflow@v3.3.0   # or pin a commit
```

A pull request that changes a requirement and forgets the rest fails. One that deletes the lock file, or entries in it, fails too. An agent can accept without rereading, and no script can tell. So the job summary lists what the pull request accepted, old wording beside new, where a person sees it:

```
Accepted since main. Whoever reviews this should agree that each was reread:
NOTE  FR-3, accepted for CLI-3, F8, NAME-2
        was: ... that id as done. It is not an error to mark an already-done ...
        now: ... that id as done. It is an error to mark an already-done ...
```

- **Commit `trace-lock.json` first.** Without it the check still finds broken references, but no rewording, and says so. Once it is there, a pull request that adds a document or finishes a task without recording it fails too, as with any lock file.
- **It guards pull requests only.** A direct push can replace the lock file unseen, so protect the branch.
- **Documents in a subfolder?** Set `path: docs` under `with:`, and `tests: tests` (from the repository root) so it finds the tags.
- **Two branches that both add work usually conflict in the lock file.** Merge as usual, then run `--accept` without IDs: it joins what both recorded and accepts nothing new.

## Compared with

What each tool's own documentation said in December 2026:

| | Checks the documents against each other | Notices a requirement reworded after the code was built | Runs in CI without a model |
|---|---|---|---|
| [Spec Kit](https://github.com/github/spec-kit) | yes: [`/speckit-analyze`](https://github.com/github/spec-kit/blob/main/templates/commands/analyze.md), an agent command | an agent command, [`/speckit-converge`](https://github.com/github/spec-kit/blob/main/templates/commands/converge.md), compares the code with the spec as it is now; "does **not** track changes" | not described |
| [Kiro](https://kiro.dev/docs/specs/best-practices/) | no check: you ask it to update the design, then sync the tasks | not automatic | not described |
| `git diff` with a CODEOWNERS rule on the spec | no | a person sees the edit; nothing names what was built on it, and nothing stays open after the merge | yes |
| [Coherence](https://github.com/fireharp/coherence), [spec-drift](https://docs.rs/crate/spec-drift/0.2.0) | code against docs: links, symbols, commands, examples | not for a single requirement | yes |
| [OpenFastTrace](https://github.com/itsallcode/openfasttrace/blob/main/doc/user_guide.md) | yes, by ID, down to tags in the source code | yes, once the author raises the revision number by hand | yes |
| [Doorstop](https://github.com/doorstop-dev/doorstop/blob/develop/docs/cli/validation.md) | yes, by ID, for requirements kept one per file | yes: the same idea, made for certified software. [Requiem](https://danieleades.github.io/requiem/maintaining/fingerprints.html) is a younger tool of the same kind | yes |
| **This** | yes, by ID | **yes, per requirement and per criterion; it names the built tasks and tagged tests to reread** | **yes** |

Spec Kit and Kiro are far more widely used, and Kiro is built into an editor. If you want an agent that plans well and you never edit a spec after building, use those. This check does not read Spec Kit's `specs/` folders; the documents have to look like the three files above. If you write requirements for an audit, or do not mind one file per requirement, use Doorstop. This is for the case in between: a few ordinary markdown files that an agent builds from and that keep changing.

## Evidence and limits

- **The check reads the two larger example projects correctly.** In them, 521 lines have something else written against them. [`measure-drift.py`](scripts/measure-drift.py) rewords each in turn, and all 521 are flagged. Reformatting them flags none. CI repeats this on every push. [`fuzz-trace-check.py`](scripts/fuzz-trace-check.py) does the same to small generated projects in many writing styles. Both show that the parser reads such documents, not how often real projects drift.
- **It does not make an agent better at finding drift.** In [18 runs](evals/README.md#does-the-drift-check-help-an-agent), agents that were told to look found the changed requirements with or without it. On one of the two projects, two of three runs with it did worse, 7 of 8 against 8 of 8, because they trusted its silence.
- **The review prompts do not beat a plain agent.** [Our eval run](evals/README.md#results) found no difference on reviewing a PRD or on keeping IDs, and a small one, 0.81 against 0.71 over three runs each, on finding contradictions across documents. That run used version 3.2.0; the case that covers the drift check [has not been run yet](evals/#running-it).
- **[todo-cli](examples/todo-cli/)** is a ten-line idea taken to reviewed code and 91 tests by Claude Sonnet 5.5, with nobody answering its questions. 56 rules for a 504-line program is too much process, and it predates scaling to the project's size.
- **[cronnext](examples/cronnext/)** is a smaller run with the current prompts, 275 lines of code and 37 tests, in which a requirement really did change after the code was built. It shows what the check said and what happened next.
- **[url-shortener](examples/url-shortener/)** is a spec that looked finished, the problems in it, and the plan the commands made from it: 12 RFCs, no code.
- **[A field report](docs/field-report.md)** from a private library, which you cannot check.

## Install the prompts

The check works without them. They write the documents for you. In Claude Code, install the plugin:

```
/plugin marketplace add nurettincoban/ai-prd-workflow
/plugin install prd-workflow@ai-prd-workflow
```

> [!IMPORTANT]
> Restart Claude Code now. A running session does not see new skills, so the first command fails with `Unknown skill` — which looks like a broken install but is only a stale session.

Then start the interview, and review the result:

```
/prd-workflow:create-prd
/prd-workflow:verify-prd
```

<details>
<summary><b>Codex, GitHub Copilot, Cursor, Gemini CLI, OpenCode, Devin, or any chat assistant</b></summary>

Install the skills into your project:

```bash
cd your-project
curl -fsSL https://raw.githubusercontent.com/nurettincoban/ai-prd-workflow/main/install.sh | bash -s -- .
```

Restart your tool after installing, for the same reason. In Codex, type `$create-prd` instead of `/create-prd`. In a chat assistant (ChatGPT, Claude.ai, …), copy a prompt from the [command table](#the-commands) and paste it in.

</details>

The full sequence, shown with the short names that `install.sh` gives the commands. With the plugin, each one carries the prefix: `/prd-workflow:extract-features`.

```
/create-prd          # interview → PRD.md   (existing code? use /document-existing instead)
/verify-prd          # gaps and contradictions → improved PRD.md + PRD-REVIEW.md
/extract-features    # → FEATURES.md
/generate-rules      # → RULES.md
/generate-rfcs       # → RFCs/ + RFCS.md, in dependency order
/test-strategy       # → TEST-STRATEGY.md, before any test is written
/implement-rfc 001   # plan → your approval → code → proof that it works
/review-rfc 001      # review in a fresh context → reviews/REVIEW-RFC-001.md
```

Run `/workflow-status` whenever you are unsure what comes next, and `/manage-changes` when requirements change.

**Not every project needs every step.** The interview records the project's size, and the later commands scale to it. To add a feature to code you already have, run `/document-existing` once, then `/manage-changes`, `/generate-rfcs` and `/implement-rfc`. If you already have a spec, start at `/verify-prd`.

## The commands

| Command | What it does | Writes | Prompt |
|---|---|---|---|
| `/create-prd` | Interviews you about the idea, a few questions at a time | `PRD.md` | [view](interactive-prd-creation-prompt.md) |
| `/document-existing` | Reads an existing codebase, then asks what the code cannot tell it | `PRD.md`, `FEATURES.md`, `RULES.md` | [view](document-existing-prompt.md) |
| `/verify-prd` | Finds gaps, contradictions, and claims that cannot be built as written | `PRD.md`, `PRD-REVIEW.md` | [view](prd-comprehensive-verification-prompt.md) |
| `/extract-features` | Turns requirements into features with permanent IDs and MoSCoW priorities | `FEATURES.md` | [view](prd-to-features-prompt.md) |
| `/generate-rules` | Sets the standards the agent must follow, with dependency versions checked against the registry | `RULES.md` | [view](prd-to-rules-prompt.md) |
| `/generate-rfcs` | Splits the work into small RFCs in dependency order, then checks each one for gaps with a fresh reader | `RFCs/`, `RFCS.md` | [view](prd-to-rfcs-prompt.md) |
| `/test-strategy` | Plans the tests for each RFC before they are written | `TEST-STRATEGY.md` | [view](testing-strategy-prompt.md) |
| `/implement-rfc <id>` | Plans, waits for your approval, writes the code, then runs the build and tests to prove each criterion | code, RFC status | [view](implementation-prompt-template.md) |
| `/review-rfc <id>` | Reviews the code against the RFC, the rules, and the test plan, in a fresh context | `reviews/`, RFC status | [view](code-review-prompt.md) |
| `/manage-changes` | Checks a change against past decisions and rules, then updates every affected document together | `changes/`, the affected documents | [view](prd-change-management-prompt.md) |
| `/workflow-status` | Reports what is done, what has drifted, and what to do next | — | [view](workflow-status-prompt.md) |

`/implement-rfc` stops after its plan and waits for you, and `/review-rfc` will not review code written in the same conversation. When files disagree, `PRD.md` wins over `FEATURES.md`, which wins over `RULES.md`, then the RFCs. The commands say which file they followed, and flag the other for correction.

## Install options

`install.sh` puts the skills where each tool looks for them:

| Tool | Folder | Run a command |
|---|---|---|
| Claude Code | `.claude/skills/`, or the plugin | `/create-prd` (plugin: `/prd-workflow:create-prd`) |
| GitHub Copilot (VS Code, CLI) | `.agents/skills/` | `/create-prd` |
| Cursor | `.agents/skills/` | `/create-prd`, from the `/` menu |
| Gemini CLI | `.agents/skills/` | `/create-prd` |
| OpenCode | `.agents/skills/` | `/create-prd` |
| Devin | `.agents/skills/` | `/create-prd` |
| Codex | `.agents/skills/` | `$create-prd`, or pick it from `/skills` |

From a clone of this repository:

```bash
./install.sh /path/to/your/project            # both folders (the default)
./install.sh /path/to/your/project --claude   # Claude Code only
./install.sh /path/to/your/project --agents   # the other tools only
```

- `install.sh` never overwrites a `SKILL.md` you have edited; `--force` replaces it after saving a backup. The bundled `scripts/` always follow the release, because an old `trace-check.py` cannot read a newer lock file.
- `--ref <tag>` installs a specific [tagged release](https://github.com/nurettincoban/ai-prd-workflow/tags) (the check needs v3.3.0 or later); in the curl line, replace `main` with the same tag: `…/ai-prd-workflow/<tag>/install.sh | bash -s -- . --ref <tag>`.
- Upgrading from v2? Add `--remove-legacy` to move the old command files into a backup folder.
- Needs `bash`, and `python3` for the traceability check. The commands write markdown files, the folders `RFCs/`, `reviews/`, `changes/` and `cold-reads/`, and `trace-lock.json` in the project root; commit them with your code. To uninstall, delete the skill folders `install.sh` created.
- Prefer copy-paste? `./copy-prompt.sh --list` shows the prompts, and `./copy-prompt.sh <file>` copies one to your clipboard.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The prompt files at the root are the source; everything else is generated or checked from them. Thank you to [Anthropic](https://www.anthropic.com) for welcoming this project into its open source program.

MIT, see [LICENSE](LICENSE).
