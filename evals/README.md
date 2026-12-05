# Evals

Automated checks that measure each agent against the [fixtures](../fixtures/README.md): synthetic projects with planted issues and an answer key.

For every run, the runner:

1. copies the fixture's `project/` folder (never the answer key) to a temporary folder;
2. runs the agent there with the Claude Code CLI in non-interactive mode, with this repository loaded as a plugin and only read-only tools (`Read`, `Grep`, `Glob`) allowed. The prompt starts with the fixture's `request` (what a user would ask, such as investigating an incident or checking drafts) or, by default, asks for a review like a pull request; the instructions that follow are the same for every fixture;
3. extracts the findings from the JSON block at the end of the answer;
4. scores them against `expected.yaml`: **recall** (planted issues found) and **false positives** (findings that match no planted issue and no allowed finding).

A run passes with **recall ≥ 80%** and **at most 2 false positives**.

## Requirements

- Python 3.10+ and `pip install -r requirements-dev.txt`
- The Claude Code CLI on the `PATH` (or pass `--cli <path>` / set `DE_AGENTS_CLI`), signed in

Runs call a model and are billed like any other session. They are not part of CI; CI only validates the fixtures and tests the scorer.

## Usage

```bash
# list fixtures, their agents and number of planted issues
python evals/run_eval.py --list

# every fixture with each agent listed in its answer key
python evals/run_eval.py

# the same, four runs at a time
python evals/run_eval.py --model sonnet --jobs 4

# three runs of everything with another model, to see how much the results vary
python evals/run_eval.py --model haiku --repeat 3 --jobs 4

# one fixture, one agent, a given model
python evals/run_eval.py --fixture dbt-incremental-schema --agent dbt-engineer --model sonnet

# show the commands and the prompt without running anything
python evals/run_eval.py --fixture join-fanout-scd2 --dry-run

# score an answer saved from a manual session (for example, after running /de-review-dbt yourself)
python evals/run_eval.py --fixture dbt-incremental-schema --agent dbt-engineer --from-output answer.md

# score the answers of an earlier run again after changing answer keys (no new runs, no cost)
python evals/run_eval.py --rescore evals/results/20261205-182900
```

Results go to `evals/results/<timestamp>-<model>/` (ignored by git): one JSON file per run with the answer, the findings, the score and the model ids that answered, plus `summary.md`:

```
Model: sonnet (claude-sonnet-5-5)
Targets: recall >= 80%, false positives <= 2

| Fixture | Agent | Recall | Missed | False positives | Duplicates | Result | Cost (USD) | Time (s) |
|---|---|---|---|---|---|---|---|---|
| join-fanout-scd2 | data-quality-engineer | 100% | - | 0 | 0 | pass | 0.10 | 51.4 |

Overall recall: 3/3 (100%); false positives: 0; runs passed: 1/1
Total cost: 0.10 USD
```

The cost is the one the CLI reports for each run. `--model` overrides the model in the agent's definition; without it, each agent runs on its own default. With `--repeat`, the table gets a Run column and the summary ends with the spread: recall, false positives and passes per repetition, and per fixture the lowest recall, how often each issue was missed and the range of false positives. The latest published results are in the [baseline](BASELINE.md).

## Reading the results

- **Missed issue**: read the answer. If the agent found it with words the patterns do not cover, add the pattern to `expected.yaml`. If the agent really missed it, improve the agent or its skills.
- **False positive**: if the finding is a real problem, specific to the project and backed by its files, add it to `allowed_findings` (or turn it into a planted issue). If it is wrong, speculative or generic advice (validate inputs, add metrics) that the project gives no reason for, leave it as a false positive and improve the agent if it keeps coming back. If it points at a mistake in the fixture itself, fix the fixture.
- **Duplicate**: check that its title really names the same problem; if a pattern is so broad that it catches other problems, tighten it.
- **Matched issue**: check the matched finding too. A broad pattern can credit a finding that is about something else.
- After changing answer keys, use `--rescore` on the run you looked at, then make a **new run**: numbers measured on the run used to calibrate the keys are optimistic.
- Models are not deterministic: run a fixture several times before drawing conclusions from one result.

## Limitations

- Matching is by file and regular expressions, so it can miss an issue described in unusual words, or credit a finding that mentions the right words for the wrong reason. Check the matched findings when a result looks too good or too bad.
- The runner relies on CLI options for non-interactive runs (`-p`, `--plugin-dir`, `--agent`, `--output-format json`, `--allowedTools`, `--permission-mode dontAsk`). If your CLI version names them differently, use `--dry-run` to see the command and adapt it.
