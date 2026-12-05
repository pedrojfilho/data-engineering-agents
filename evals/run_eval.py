#!/usr/bin/env python3
"""Run agents on fixtures and score what they find against each fixture's answer key.

Each run copies the fixture's project/ folder (never the answer key) to a temporary folder, runs the
agent there in non-interactive, read-only mode with this repository loaded as a plugin, extracts the
findings from the answer and scores them (see scoring.py).

Examples:
    python evals/run_eval.py --list
    python evals/run_eval.py                                    # every fixture, with each of its agents
    python evals/run_eval.py --fixture dbt-incremental-schema --model sonnet
    python evals/run_eval.py --model haiku --repeat 3 --jobs 4         # three runs of everything, spread
    python evals/run_eval.py --fixture join-fanout-scd2 --agent data-quality-engineer --dry-run
    python evals/run_eval.py --fixture join-fanout-scd2 --agent data-quality-engineer --from-output answer.md

Results are written to evals/results/<timestamp>-<model>/ (ignored by git).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scoring import (
    MAX_FALSE_POSITIVES,
    RECALL_TARGET,
    extract_findings,
    load_answer_key,
    score,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = REPO_ROOT / "fixtures"
RESULTS = REPO_ROOT / "evals" / "results"
READ_ONLY_TOOLS = "Read,Grep,Glob"
BLOCKED_TOOLS = "Bash,Edit,Write,NotebookEdit,WebFetch,WebSearch"

DEFAULT_REQUEST = "Review the project in the current directory as you would review a pull request for your team."

PROMPT_INSTRUCTIONS = """- Read DATA_PLATFORM.md and every file of the project.
- The project is an excerpt of the repository, like the files of a pull request: files it refers to but does
  not include (source code, deployment definitions, tests) exist elsewhere. Do not report them as missing.
- This review is non-interactive: do not ask questions. Where you would ask, state your assumption in the finding.
- Report problems that the files and DATA_PLATFORM.md show. Leave out generic advice (more logging or metrics,
  extra input validation, permissions or policies as code) that the project gives no specific reason for.
- Report each distinct problem as a separate finding: correctness, data quality, performance, security,
  operability, accuracy of documents and messages, and anything that breaks a rule of DATA_PLATFORM.md.
  Do not report style preferences.
- Do not change any file.

End your answer with one fenced JSON block in exactly this shape:

```json
{"findings": [{"file": "path/relative/to/the/project", "line": 1, "severity": "high|medium|low",
  "title": "short title", "description": "what is wrong, why it matters and how to fix it"}]}
```
"""


def plugin_name() -> str:
    manifest = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    return manifest["name"]


def list_fixtures() -> list[Path]:
    return sorted(p for p in FIXTURES.iterdir() if (p / "expected.yaml").is_file())


def build_prompt(request: str | None = None) -> str:
    """The fixture's request (what a user would ask the agent), followed by the common instructions."""
    return f"{request or DEFAULT_REQUEST}\n\n{PROMPT_INSTRUCTIONS}"


def build_command(cli: str, agent: str, model: str | None, max_turns: int, prompt: str) -> list[str]:
    command = [
        cli, "-p", prompt,
        "--plugin-dir", str(REPO_ROOT),
        "--agent", f"{plugin_name()}:{agent}",
        "--output-format", "json",
        "--allowedTools", READ_ONLY_TOOLS,
        "--disallowedTools", BLOCKED_TOOLS,
        "--permission-mode", "dontAsk",
        "--no-session-persistence",
        "--max-turns", str(max_turns),
    ]
    if model:
        command += ["--model", model]
    return command


def run_agent(fixture: Path, command: list[str], timeout: int) -> dict[str, Any]:
    """Run the CLI on a temporary copy of the fixture's project. Returns answer text and metadata."""
    with tempfile.TemporaryDirectory(prefix="de-eval-") as tmp:
        workdir = Path(tmp) / "project"
        shutil.copytree(fixture / "project", workdir)
        # A run started from inside a Claude Code session must not be treated as a nested session.
        env = {name: value for name, value in os.environ.items() if name != "CLAUDECODE"}
        started = time.monotonic()
        completed = subprocess.run(
            command, cwd=workdir, capture_output=True, text=True, encoding="utf-8",
            timeout=timeout, check=False, env=env,
        )
        duration = round(time.monotonic() - started, 1)
    if completed.returncode != 0:
        return {"error": f"exit code {completed.returncode}: {completed.stderr.strip()[:2000]}",
                "duration_s": duration}
    try:
        output = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return {"answer": completed.stdout, "duration_s": duration}
    if output.get("is_error"):
        return {"error": str(output.get("result", "unknown error"))[:2000], "duration_s": duration}
    return {
        "answer": output.get("result", ""),
        "duration_s": duration,
        "cost_usd": output.get("total_cost_usd"),
        "models": models_used(output),
    }


def models_used(output: dict[str, Any]) -> list[str]:
    """Model ids the CLI reports for the run, most expensive first: shows which model actually answered."""
    usage = output.get("modelUsage")
    if not isinstance(usage, dict):
        return []
    return sorted(usage, key=lambda name: -(usage[name] or {}).get("costUSD", 0))


def evaluate(fixture: Path, answer: str) -> dict[str, Any]:
    key = load_answer_key(fixture / "expected.yaml")
    try:
        findings = extract_findings(answer)
    except ValueError as error:
        return {"error": str(error), "findings": [], "score": None}
    return {"findings": findings, "score": score(findings, key)}


def _cost(value: Any) -> str:
    return f"{value:.2f}" if isinstance(value, (int, float)) else "-"


def summary_text(results: list[dict[str, Any]]) -> str:
    models = sorted({r.get("model") or "agent default" for r in results})
    used = sorted({name for r in results for name in r.get("models") or []})
    repeated = any(r.get("run", 1) > 1 for r in results)
    lines = [
        f"Model: {', '.join(models)}" + (f" ({', '.join(used)})" if used else ""),
        f"Targets: recall >= {RECALL_TARGET:.0%}, false positives <= {MAX_FALSE_POSITIVES}",
        "",
        "| Fixture | Agent | " + ("Run | " if repeated else "")
        + "Recall | Missed | False positives | Duplicates | Result | Cost (USD) | Time (s) |",
        "|---|---|" + ("---|" if repeated else "") + "---|---|---|---|---|---|---|",
    ]
    for result in sorted(results, key=lambda r: (r["fixture"], r["agent"], r.get("run", 1))):
        s = result.get("score")
        cost, duration = _cost(result.get("cost_usd")), result.get("duration_s", "-")
        first = f"| {result['fixture']} | {result['agent']} | " + (f"{result.get('run', 1)} | " if repeated else "")
        if s is None:
            lines.append(first + f"- | - | - | - | error: {result.get('error', 'unknown')} | {cost} | {duration} |")
            continue
        missed = ", ".join(s["missed"]) or "-"
        verdict = "pass" if s["passed"] else "fail"
        lines.append(
            first + f"{s['recall']:.0%} | {missed} "
            f"| {len(s['false_positives'])} | {len(s.get('duplicates', []))} | {verdict} | {cost} | {duration} |"
        )
    scored = [r["score"] for r in results if r.get("score")]
    if scored:
        found = sum(len(s["matched"]) for s in scored)
        planted = sum(s["issues"] for s in scored)
        passed = sum(1 for s in scored if s["passed"])
        lines += ["", f"Overall recall: {found}/{planted} ({found / planted:.0%}); "
                      f"false positives: {sum(len(s['false_positives']) for s in scored)}; "
                      f"runs passed: {passed}/{len(results)}"]
    costs = [r["cost_usd"] for r in results if isinstance(r.get("cost_usd"), (int, float))]
    if costs:
        lines.append(f"Total cost: {sum(costs):.2f} USD")
    if repeated:
        lines += spread_lines(results)
    return "\n".join(lines) + "\n"


def _range(values: list[int]) -> str:
    return f"{min(values)}" if min(values) == max(values) else f"{min(values)}-{max(values)}"


def spread_lines(results: list[dict[str, Any]]) -> list[str]:
    """How much the results vary between repeated runs: per run, then per fixture and agent."""
    lines = ["", "## Spread", "", "| Run | Recall | False positives | Passed | Errors |", "|---|---|---|---|---|"]
    for run in sorted({r.get("run", 1) for r in results}):
        group = [r for r in results if r.get("run", 1) == run]
        scored = [r["score"] for r in group if r.get("score")]
        found = sum(len(s["matched"]) for s in scored)
        planted = sum(s["issues"] for s in scored)
        lines.append(f"| {run} | {found}/{planted} | {sum(len(s['false_positives']) for s in scored)} "
                     f"| {sum(1 for s in scored if s['passed'])}/{len(group)} | {len(group) - len(scored)} |")
    lines += ["", "| Fixture | Agent | Runs | Recall (min) | Missed (times) | False positives (range) | Passed |",
              "|---|---|---|---|---|---|---|"]
    for fixture, agent in sorted({(r["fixture"], r["agent"]) for r in results}):
        group = [r for r in results if (r["fixture"], r["agent"]) == (fixture, agent)]
        scored = [r["score"] for r in group if r.get("score")]
        if not scored:
            lines.append(f"| {fixture} | {agent} | {len(group)} | - | - | - | 0/{len(group)} |")
            continue
        missed: dict[str, int] = {}
        for s in scored:
            for issue in s["missed"]:
                missed[issue] = missed.get(issue, 0) + 1
        missed_text = ", ".join(f"{issue} ({count})" for issue, count in sorted(missed.items())) or "-"
        lines.append(
            f"| {fixture} | {agent} | {len(group)} | {min(s['recall'] for s in scored):.0%} | {missed_text} "
            f"| {_range([len(s['false_positives']) for s in scored])} "
            f"| {sum(1 for s in scored if s['passed'])}/{len(group)} |"
        )
    return lines


def write_summary(folder: Path, results: list[dict[str, Any]]) -> str:
    text = summary_text(results)
    (folder / "summary.md").write_text(text, encoding="utf-8")
    return text


SAVED_FIELDS = ("fixture", "agent", "model", "run", "models", "answer", "error", "duration_s", "cost_usd")


def rescore(source: Path, results_root: Path = RESULTS) -> tuple[Path, list[dict[str, Any]]]:
    """Score the answers saved in a results folder again with the current answer keys, without new runs."""
    folder = results_root / (datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + "-rescored")
    folder.mkdir(parents=True, exist_ok=True)
    results = []
    for path in sorted(source.glob("*__*.json")):
        saved = json.loads(path.read_text(encoding="utf-8"))
        result = {name: saved[name] for name in SAVED_FIELDS if name in saved}
        result["rescored_from"] = path.parent.name
        key_path = FIXTURES / saved.get("fixture", "") / "expected.yaml"
        if "answer" in saved and key_path.is_file():
            result.update(evaluate(key_path.parent, saved["answer"]))
        else:
            result["score"] = None
            result.setdefault("error", "no saved answer or unknown fixture")
        (folder / path.name).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        results.append(result)
    write_summary(folder, results)
    return folder, results


def results_folder(model: str | None, results_root: Path = RESULTS) -> Path:
    """A new folder per run, named by time and model, so that runs of different models never share one."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    name = stamp + ("-" + re.sub(r"[^A-Za-z0-9._-]+", "_", model) if model else "")
    folder = results_root / name
    suffix = 2
    while folder.exists():
        folder = results_root / f"{name}-{suffix}"
        suffix += 1
    folder.mkdir(parents=True)
    return folder


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fixture", action="append", help="fixture to run (repeatable); default: all")
    parser.add_argument("--agent", help="run only this agent; default: the agents listed in each answer key")
    parser.add_argument("--model", help="model alias or name passed to the CLI")
    parser.add_argument("--max-turns", type=int, default=40)
    parser.add_argument("--timeout", type=int, default=900, help="seconds per run")
    parser.add_argument("--jobs", type=int, default=1, help="runs to execute in parallel (default: 1)")
    parser.add_argument("--repeat", type=int, default=1,
                        help="run every fixture and agent this many times, to measure the spread (default: 1)")
    parser.add_argument("--cli", default=os.environ.get("DE_AGENTS_CLI", "claude"),
                        help="CLI executable (default: claude, or $DE_AGENTS_CLI)")
    parser.add_argument("--dry-run", action="store_true", help="print the commands without running them")
    parser.add_argument("--from-output", type=Path, help="score a saved answer instead of running the CLI")
    parser.add_argument("--list", action="store_true", help="list fixtures, agents and planted issues")
    parser.add_argument("--rescore", type=Path, metavar="RESULTS_FOLDER",
                        help="score the answers saved in a results folder again with the current answer keys")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    available = {p.name: p for p in list_fixtures()}

    if args.list:
        for name, path in available.items():
            key = load_answer_key(path / "expected.yaml")
            print(f"{name}: agents={', '.join(key.agents)}; issues={len(key.issues)}")
        return 0

    if args.rescore:
        if not args.rescore.is_dir():
            print(f"Not a results folder: {args.rescore}", file=sys.stderr)
            return 2
        folder, results = rescore(args.rescore)
        print(summary_text(results))
        print(f"Details: {folder}")
        return 0 if results and all(r.get("score") and r["score"]["passed"] for r in results) else 1

    unknown = [name for name in args.fixture or [] if name not in available]
    if unknown:
        print(f"Unknown fixture(s): {', '.join(unknown)}. Use --list.", file=sys.stderr)
        return 2
    fixtures = [available[name] for name in args.fixture] if args.fixture else list(available.values())

    runs = []
    for fixture in fixtures:
        agents = [args.agent] if args.agent else load_answer_key(fixture / "expected.yaml").agents
        runs += [(fixture, agent) for agent in agents]
    if args.agent and not (REPO_ROOT / "agents" / f"{args.agent}.md").is_file():
        print(f"Unknown agent: {args.agent}", file=sys.stderr)
        return 2
    if args.repeat < 1:
        print("--repeat must be at least 1.", file=sys.stderr)
        return 2

    if args.from_output:
        if len(runs) != 1:
            print("--from-output needs exactly one fixture and one agent.", file=sys.stderr)
            return 2
        fixture, agent = runs[0]
        result = {"fixture": fixture.name, "agent": agent,
                  **evaluate(fixture, args.from_output.read_text(encoding="utf-8"))}
        print(json.dumps(result.get("score") or result, indent=2))
        return 0 if result.get("score") and result["score"]["passed"] else 1

    if args.dry_run:
        for fixture, agent in runs:
            prompt = build_prompt(load_answer_key(fixture / "expected.yaml").request)
            command = build_command(args.cli, agent, args.model, args.max_turns, prompt)
            shown = ["<prompt>" if part == prompt else part for part in command]
            print(f"[{fixture.name} / {agent}] cwd=<temporary copy of {fixture.name}/project>")
            print("  " + " ".join(shown))
            print("\n  Prompt:\n" + "\n".join("    " + line for line in prompt.splitlines()) + "\n")
        return 0

    if shutil.which(args.cli) is None:
        print(f"CLI not found: {args.cli}. Install it or pass --cli.", file=sys.stderr)
        return 2

    folder = results_folder(args.model)

    def run_one(fixture: Path, agent: str, run_number: int) -> dict[str, Any]:
        label = f"{agent} on {fixture.name}" + (f" (run {run_number})" if args.repeat > 1 else "")
        print(f"Running {label}...", flush=True)
        prompt = build_prompt(load_answer_key(fixture / "expected.yaml").request)
        command = build_command(args.cli, agent, args.model, args.max_turns, prompt)
        try:
            run = run_agent(fixture, command, args.timeout)
        except subprocess.TimeoutExpired:
            run = {"error": f"timeout after {args.timeout}s"}
        result = {"fixture": fixture.name, "agent": agent, "model": args.model, "run": run_number, **run}
        if "answer" in run:
            result.update(evaluate(fixture, run["answer"]))
        else:
            result["score"] = None
        suffix = f"__{run_number}" if args.repeat > 1 else ""
        (folder / f"{fixture.name}__{agent}{suffix}.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        s = result.get("score")
        status = (f"recall {s['recall']:.0%}, {len(s['false_positives'])} false positive(s)" if s
                  else f"error: {result.get('error', 'unknown')}")
        print(f"Done {label}: {status}", flush=True)
        return result

    # Whole repetitions first, so that an interrupted session still leaves complete runs.
    scheduled = [(fixture, agent, number) for number in range(1, args.repeat + 1) for fixture, agent in runs]
    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        results = list(pool.map(lambda item: run_one(*item), scheduled))

    print()
    print(write_summary(folder, results))
    print(f"Details: {folder}")
    return 0 if all(r.get("score") and r["score"]["passed"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
