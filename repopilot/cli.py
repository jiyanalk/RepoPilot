"""Command line entrypoint for RepoPilot."""

from __future__ import annotations

import argparse
from pathlib import Path

from repopilot.agent import RepoPilotAgent, RepoPilotConfig
from repopilot.eval.runner import EvalRunner
from repopilot.workspace import summarize_command_result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="repopilot",
        description="Repository maintenance agent scaffold built on top of OpenHands SDK concepts.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run a single repository maintenance task.")
    run_parser.add_argument("--repo", required=True, help="Path to the target repository.")
    run_parser.add_argument("--task", required=True, help="Task description for the agent.")
    run_parser.add_argument(
        "--test-command",
        default="pytest -q",
        help="Command used to run tests in the target repository.",
    )
    run_parser.add_argument(
        "--backend",
        choices=("mock", "openhands"),
        default="mock",
        help="Backend implementation to use.",
    )
    run_parser.add_argument("--verbose", action="store_true", help="Print verbose execution details.")
    run_parser.add_argument("--trace", action="store_true", help="Persist execution trace logs.")

    eval_parser = subparsers.add_parser("eval", help="Run evaluation tasks from a directory.")
    eval_parser.add_argument("task_dir", help="Directory containing evaluation task definitions.")
    eval_parser.add_argument(
        "--backend",
        choices=("mock", "openhands"),
        default="mock",
        help="Backend implementation to use.",
    )
    eval_parser.add_argument("--verbose", action="store_true", help="Print verbose execution details.")
    eval_parser.add_argument("--trace", action="store_true", help="Persist execution trace logs.")

    return parser


def run_command(args: argparse.Namespace) -> int:
    config = RepoPilotConfig(
        repo_path=Path(args.repo),
        task=args.task,
        test_command=args.test_command,
        backend=args.backend,
        verbose=args.verbose,
        trace=args.trace,
    )
    result = RepoPilotAgent(config).run()
    print_run_result(result, verbose=args.verbose)
    return 0 if result["success"] else 1


def eval_command(args: argparse.Namespace) -> int:
    try:
        runner = EvalRunner(
            task_dir=args.task_dir,
            backend_name=args.backend,
            verbose=args.verbose,
            trace=args.trace,
        )
        results = runner.run_all()
    except Exception as exc:
        print(f"Eval error: {exc}")
        return 1

    success_count = sum(1 for item in results if item.get("success"))
    test_passed_count = sum(1 for item in results if item.get("test_passed"))
    print(f"Total tasks: {len(results)}")
    print(f"Success count: {success_count}")
    print(f"Test passed count: {test_passed_count}")
    print(f"Results path: {runner.results_path}")
    print(f"Eval report path: {runner.eval_report_path}")
    print(f"Task success rate: {runner.metrics.get('task_success_rate', 0.0)}")
    print(f"Test pass rate: {runner.metrics.get('test_pass_rate', 0.0)}")
    print(f"Average runtime: {runner.metrics.get('avg_runtime_seconds', 0.0)}")
    if not results:
        print("No eval tasks were found.")
    return 0


def print_run_result(result: dict[str, object], verbose: bool = False) -> None:
    """Print a compact MVP summary for a single RepoPilot run."""
    print(f"Task: {result.get('task')}")
    print(f"Repo path: {result.get('repo_path')}")
    print(f"Backend: {result.get('backend')}")
    initial_test = result.get("initial_test") or {}
    final_test = result.get("final_test") or {}
    print(f"Initial test returncode: {initial_test.get('returncode')}")
    print(f"Final test returncode: {final_test.get('returncode')}")
    print(f"Success: {result.get('success')}")
    changed_files = result.get("changed_files", [])
    if isinstance(changed_files, list):
        changed_files_summary = ", ".join(str(item) for item in changed_files) or "None"
    else:
        changed_files_summary = str(changed_files)
    print(f"Changed files: {changed_files_summary}")
    print(f"Report path: {result.get('report_path')}")
    print(f"Trace path: {result.get('trace_path')}")
    print(f"Agent summary: {result.get('agent_summary')}")
    print(f"Error: {result.get('error')}")

    if verbose:
        print("Git status:")
        print(result.get("git_status") or "None")
        print("Initial test summary:")
        print(summarize_command_result(initial_test))
        print("Final test summary:")
        print(summarize_command_result(final_test))


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "run":
        return run_command(args)
    if args.command == "eval":
        return eval_command(args)

    parser.error(f"Unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
