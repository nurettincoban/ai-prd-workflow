# Evals

A [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals) suite that measures what the workflow adds over a plain agent. Three of the four cases have been run. Every case runs twice: with this plugin loaded, and without it. The difference (Δ) is what the workflow contributed. So far that is almost nothing on single steps; see [Results](#results).

| Case | Fixture | What a grader checks |
|---|---|---|
| `verify-prd-finds-planted-problems` | The v2.0 url-shortener `PRD.md` | The review names one of ten problems found by hand, such as the 10,000 vs 10M scale contradiction or HTTP 301 caching breaking click analytics |
| `workflow-status-finds-planted-gaps` | All v2.0 url-shortener artifacts | The status report names one of the cross-document gaps, such as F7 having no RFC or no RFC building the UI |
| `workflow-status-finds-reworded-specs` (not run yet) | The finished todo-cli example, then three commits that each reword a requirement, a rule or a criterion | The answer names what was built on the old wording, such as RFC-003 after FR-3 changed |
| `extract-features-keeps-ids` | v2.0 `PRD.md` + `FEATURES.md` + RFCs, with two requirements added to the earliest category | Existing feature IDs keep their meaning and the new features take F19 and F20 — the RFCs cite features by number |

The fixtures come from [`examples/url-shortener/before/`](../examples/url-shortener/before/), and the problems they contain are listed in [`examples/url-shortener/README.md`](../examples/url-shortener/README.md).

## Results

Every case except `workflow-status-finds-reworded-specs`, run once on 2026-11-17 with the plugin at 3.2.0 on Claude Code 2.1.326 and its default model: 3 runs per case and arm, $1.70 in all.

| Case | With the plugin | Without | Δ |
|---|---|---|---|
| `verify-prd-finds-planted-problems` | 1.00 (3 of 3 runs found all 10) | 1.00 (3 of 3) | 0 |
| `extract-features-keeps-ids` | 1.00 | 1.00 | 0 |
| `workflow-status-finds-planted-gaps` | 0.81 (runs: 0.86, 1.00, 0.57) | 0.71 (0.71 each) | +0.10 |

What this says:

- **A plain agent, asked to review the PRD, finds the same ten problems.** The `/verify-prd` numbers elsewhere in this repository show what the command finds. They do not show that the command is why. On this fixture, it isn't.
- **IDs survived without the plugin too.** The prompt names the existing features file, and that was enough.
- **The cross-document check is the one place the workflow added something.** One run with the plugin found all seven gaps, which no run without it did. Without the plugin, the agent missed the stale versions twice and the downgraded blocklist every time. With it, results varied more, from 0.57 to 1.00.
- **Three runs are too few to call a +0.10 difference.** These cases test whether a single step finds problems. They do not test what the workflow is mainly for: carrying decisions from one document to the next, and keeping later steps honest about what earlier ones left open.
- **They also never let the workflow use its script.** `trace-check.py` needs Bash, and these cases do not allow it, so the numbers measure the prompts alone.

`workflow-status-finds-reworded-specs` was added in 3.3.0 to cover both gaps. **It has not been run yet**, so there is no number for it, good or bad. Both arms get Bash and the same git history and the same `trace-lock.json`; only the plugin arm has the script that reads it.

## Does the drift check help an agent?

Asked directly, no. This comparison ran on 2026-12-22 with subagents inside Claude Code, on Claude Sonnet, and not with `claude plugin eval`, so treat it as a different and weaker kind of evidence than the table above. One group had the project and a plain question ("which documents and code no longer match PRD.md and RULES.md?"). The other also had `/workflow-status`, `trace-check.py` and a recorded `trace-lock.json`. Each fixture got eight rewordings that change the meaning and eight that do not. Three runs per group.

| Fixture | Plain agent, meaningful changes found | With the workflow |
|---|---|---|
| todo-cli, the edits visible in git history | 8, 8, 8 of 8 | 8, 8, 8 |
| todo-cli, history squashed into one commit | 8, 8, 8 | 8, 7, 7 |
| url-shortener (373 KB of documents), squashed | 8, 8, 8 | 8, 8, 8 |

- **The script did not make agents find more.** Given the whole project and the right question, they compare values across documents by themselves.
- **On the squashed todo-cli it made two of three runs worse.** The script said nothing about an RFC that was still In progress, and the agents took its silence as an answer. It now warns about unfinished RFCs, and `/workflow-status` tells the agent not to stop at its list. We have not rerun the comparison since.
- **What the runs with it had that the others did not:** the old wording of each change, when git no longer had it, and an explicit list of the rewordings that changed nothing.

So the reason to use the check is not a smarter agent. It is that nobody has to ask: it runs on every commit without a model.

## Running it

You need Claude Code 2.1.269 or later. From the repository root:

```bash
claude plugin eval . --scaffold --allow-tools Write Edit "Bash(python3:*)" "Bash(git:*)"
```

- `--scaffold` lets each case's `scaffold.sh` copy its fixture into the run's empty workspace and commit it to a throwaway git repository.
- `--allow-tools Write Edit` lets the agent write `PRD-REVIEW.md` and update `FEATURES.md`. The two Bash grants are only for `workflow-status-finds-reworded-specs`, whose skill runs `trace-check.py`; leave them out to run the other cases, which also work on native Windows.
- Every run is a real model call on your account. The full suite is 4 cases × 3 runs × 2 arms, plus the agent's own work on each. Add `--max-cost-usd 10` to cap spend, and `--case <name> --runs 1 --ablation none` to iterate on one case cheaply.

## How the graders work

All graders except `skill-fired` are regular expressions. They cost nothing, and they read a long file the same way every run. Except for the case added in 3.3.0, each was checked two ways before it was committed:

| Case | Real fresh-context run of the command | The fixture itself |
|---|---|---|
| `verify-prd-finds-planted-problems` | 10 of 10 graders match | 0 of 10 match |
| `workflow-status-finds-planted-gaps` | 6 of 7 match — the miss is real: the run did not flag the stale Node and React versions | 0 of 7 match |
| `workflow-status-finds-reworded-specs` | not run yet; the patterns match the output of `trace-check.py` on the fixture | not checked: the fixture is a whole project, and graders read only the final message |
| `extract-features-keeps-ids` | 7 of 7 match (new features became F19 and F20; F1–F18 unchanged) | on a copy with F7 renumbered, the F7 grader fails |

A grader that matched the fixture would give credit to an agent that merely quoted a problem without noticing it; four early patterns did exactly that and were tightened.

`skill-fired` checks that the skill was actually invoked. In a two-arm run it is reported but not scored, since it can never pass without the plugin.

A regex can still reward an agent that mentions a problem without understanding it, and miss one phrased in an unexpected way. Treat a single run's score as noisy, and compare Δ across the default three runs.
