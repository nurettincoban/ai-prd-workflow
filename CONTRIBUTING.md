# Contributing

Send a pull request that says what you changed and why. Edit the prompt files at the root, never `skills/`: [Source of Truth](#source-of-truth--generated-files) says how one becomes the other, and which checks to run.

## Submitting New Prompts

New prompt files should follow these conventions:

- **Naming**: `<descriptive-name>-prompt.md` (e.g., `api-design-prompt.md`)
- **Structure**: Every prompt should include:
  - One sentence that says what the command produces; a role ("you are an expert ...") adds nothing
  - Input description (what documents/context the AI needs)
  - Numbered steps or sections for the task
  - An output format section (what the deliverable looks like)
- **Length**: Aim for 40-70 lines of command-specific instructions; the shared sections described below don't count. If yours exceeds 80, look for redundancy to cut.
- **Terminology**: Use MoSCoW (Must/Should/Could/Won't have) for any prioritization language.
- **Tool-agnostic**: Do not use tool-specific syntax (e.g., Cursor's `@file` references). Reference files by name.

## Prompt Quality Guidelines

- **Trust modern LLMs**: Don't include instructions for markdown formatting, being clear, or being specific. Modern models do this by default.
- **Say it once**: If an instruction appears more than twice, consolidate it into one clear statement.
- **Be concrete**: "Review for security vulnerabilities" is better than "ensure the code is secure."
- **Focus on what's unique**: Only include instructions that the AI wouldn't do by default.

## Source of Truth & Generated Files

The prompt `.md` files at the repo root are the single source of truth — they are also what copy-paste users read. `skills/` is **generated** from them by `./install.sh --build` and committed, because the Claude Code plugin, `install.sh` and the skills CLI all ship it as is. Never edit `skills/` by hand. (`.claude-plugin/` manifests are hand-maintained.)

After adding or editing a prompt:

1. If it's a new prompt, add it to the `COMMANDS` mapping in `install.sh` (name, source file, a description that says when to use it, argument hint, options), to the `show_prompts` list in `copy-prompt.sh`, and to the contracts table below
2. Run `./install.sh --build` to regenerate `skills/`
3. Run `python3 scripts/check-prompts.py`, `python3 -m unittest discover scripts` and `bash scripts/test-install.sh`
4. Commit the regenerated files together with your prompt change — CI fails if `skills/` drifts from the source prompts

`site/` is the landing page at https://nurettincoban.github.io/ai-prd-workflow/, hand-written and deployed by `.github/workflows/pages.yml` on every push to `main` that touches it. It restates the README in shorter form, so when the README's commands, install steps or evidence change, change `site/index.html` too. Its images are copied from `.github/` at deploy time; do not add copies to `site/`.

Releasing: bump `VERSION` in `install.sh` and `version` in `.claude-plugin/plugin.json`, add the CHANGELOG entry, run `./install.sh --build` (every skill carries the version), and tag `vX.Y.Z`. `check-prompts.py` fails if the three disagree.

## Shared Sections

A few sections appear word for word in several prompts, because every prompt must still work on its own when pasted into a chat. Their canonical text lives in `shared/`:

| File | Used by |
|---|---|
| `shared/classify-product-type.md` | prompts that write the PRD and classify the product |
| `shared/product-type.md` | prompts that read the classification from PRD.md |
| `shared/rfc-status.md` | prompts that read or set an RFC's Status |
| `shared/write-answers-back.md` | prompts in which the user answers a question that a file records |
| `shared/self-check.md` | prompts that generate an artifact |
| `shared/when-artifacts-conflict.md` | prompts that read several artifacts |
| `shared/when-a-question-has-no-answer.md` | prompts that may have to decide something without the user |

Edit the file in `shared/`, then run `python3 scripts/check-prompts.py --fix` to copy it into every prompt that has that section. CI fails when a copy differs. `--fix` refuses to overwrite a section that holds more than the shared text — content after a shared section needs its own `## ` heading.

## Artifact Contracts

The commands talk to each other only through files. Each row below says what a command reads and what it writes, and `scripts/check-prompts.py` (run in CI) fails when:

- a command reads an artifact no command writes,
- a command writes an artifact nothing reads — `/workflow-status` reads everything to report status, which does not count,
- a prompt never mentions an artifact its row declares, or
- this table and `install.sh` disagree about which commands exist.

Every one of those has shipped as a real bug: a review record no command produced, a test plan the implementer never opened, rule IDs cited everywhere and created nowhere. When you change what a prompt reads or writes, change its row in the same commit.

<!-- contracts:start -->
| Command | Prompt | Reads | Writes |
|---|---|---|---|
| `/create-prd` | interactive-prd-creation-prompt.md | code | PRD.md |
| `/document-existing` | document-existing-prompt.md | code, trace-lock.json | PRD.md, FEATURES.md, RULES.md, trace-lock.json |
| `/verify-prd` | prd-comprehensive-verification-prompt.md | PRD.md, code, trace-lock.json | PRD.md, PRD-REVIEW.md, trace-lock.json |
| `/extract-features` | prd-to-features-prompt.md | PRD.md, PRD-REVIEW.md, trace-lock.json | FEATURES.md, trace-lock.json |
| `/generate-rules` | prd-to-rules-prompt.md | PRD.md, PRD-REVIEW.md, FEATURES.md, code, trace-lock.json | RULES.md, trace-lock.json |
| `/generate-rfcs` | prd-to-rfcs-prompt.md | PRD.md, PRD-REVIEW.md, FEATURES.md, RULES.md, cold-reads/, trace-lock.json | RFCs/, RFCS.md, cold-reads/, trace-lock.json |
| `/test-strategy` | testing-strategy-prompt.md | PRD.md, FEATURES.md, RULES.md, RFCs/, code, trace-lock.json | TEST-STRATEGY.md, RFCs/, RFCS.md, trace-lock.json |
| `/implement-rfc` | implementation-prompt-template.md | PRD.md, FEATURES.md, RULES.md, RFCs/, RFCS.md, TEST-STRATEGY.md, reviews/, cold-reads/, changes/, trace-lock.json | code, RFCs/, RFCS.md, PRD.md, FEATURES.md, RULES.md, trace-lock.json |
| `/review-rfc` | code-review-prompt.md | PRD.md, FEATURES.md, RULES.md, RFCs/, RFCS.md, TEST-STRATEGY.md, reviews/, code, trace-lock.json | reviews/, RFCS.md, FEATURES.md |
| `/manage-changes` | prd-change-management-prompt.md | PRD.md, PRD-REVIEW.md, FEATURES.md, RULES.md, RFCs/, RFCS.md, changes/, code, trace-lock.json | changes/, PRD.md, FEATURES.md, RULES.md, RFCs/, RFCS.md, trace-lock.json |
| `/workflow-status` | workflow-status-prompt.md | PRD.md, PRD-REVIEW.md, FEATURES.md, RULES.md, RFCs/, RFCS.md, TEST-STRATEGY.md, reviews/, changes/, code, trace-lock.json | — |
<!-- contracts:end -->

## Spec Drift

`trace-lock.json` holds the wording, and a fingerprint of it, of every requirement, rule, feature and criterion that something else relies on. These rules keep it worth having:

- **`--accept` without IDs never accepts a change**, only links nobody recorded yet. Do not add a flag that accepts everything: an agent told to "fix every FAIL" would use it.
- **Formatting, Status values and Implementation Notes are not changes.** A check that fails on a reflowed paragraph gets switched off.
- **Accept one change at a time.** `RFC-001:SEC-3` accepts one change for one document. A plain `RFC-001` accepts everything under it and prints what that was.
- **Silence must mean "nothing changed".** Agents trust a quiet check: in one comparison they missed a change only because the script said nothing about an unfinished RFC. What it cannot read, or does not fail on, it reports as a warning.
- **An RFC whose predecessor changed is a warning, not a failure.** Most RFCs use a small part of a predecessor. So is a criterion that changed under an RFC still being built.

### What the check ignores

`trace-check.py` does not count these as a change of wording: emphasis, backticks, line breaks, list markers, checkboxes, heading levels, HTML comments, and table columns named status, state, owner, assignee, estimate, effort, points, complexity, sprint, milestone, release, due, date, progress, issue, ticket, jira, link, pr, file, files, rfc, rfcs, tested, verified or covered by (`PROGRESS_COLUMNS`). Every name in that list is a place where an edit passes unseen, so add one only when it can never hold what a requirement asks for.

`python3 scripts/measure-drift.py` rewords every relied-on line of url-shortener and todo-cli, one at a time, and fails on any miss or false alarm. `python3 scripts/fuzz-trace-check.py` does the same on small projects that `random_projects.py` generates, in the many ways people write requirements, criteria and tables; give it a first seed and a count to run more than CI does (`0 900` takes about 90 seconds). Run both after touching the parsing in `trace-check.py`: two of our own fixes there once made it blind to an edit it had caught before. A style of document that the check misreads belongs in the generator. If a change there makes documents nobody edited look reworded, as the test on `examples/cronnext` shows, raise `READER`: users with an older lock are then told that the script changed.

## README Translations

The `README.*.md` files (Simplified Chinese, Turkish, Japanese, Korean, Spanish) translate `README.md`, and each says the English version wins when they differ. When you change `README.md`, update the translations if you can. If you can't, say so in the pull request so a maintainer or another contributor can; commands, code and file names stay in English in every language.

## Modifying Existing Prompts

- Explain the rationale for your changes in the PR description
- If trimming content, note what was removed and why it's unnecessary
- Keep the overall structure consistent with other prompts in the repo

## Testing Prompts

Run the prompt on a realistic input and say in the pull request what came out, good or bad, and on which model. A second vendor's model is welcome: every number in this repository so far comes from Claude models.

## Questions?

Open an issue if you have questions or ideas you'd like to discuss before contributing.
