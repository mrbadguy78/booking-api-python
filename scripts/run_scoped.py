"""Run exactly one test file or pytest node.

Exit codes: 0 passed, 1 failed, 2 rejected selector, 4 unknown node,
5 no test ran. Other pytest exit codes pass through.
"""

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SELECTOR = re.compile(
    r"tests/(?:[A-Za-z0-9_]+/)*test_[A-Za-z0-9_]+\.py"
    r"(?:(?:::[A-Za-z_][A-Za-z0-9_]*)+(?:\[[A-Za-z0-9_.,:+-]+\])?)?"
)


class ExecutionCounter:
    def __init__(self) -> None:
        self.executed = 0

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        if report.when == "call" and not report.skipped:
            self.executed += 1


def validation_error(selector: str) -> str | None:
    if not selector:
        return "TEST is required, for example TEST=tests/unit/test_reservations.py"
    if not SELECTOR.fullmatch(selector):
        return "TEST must name one test file under tests/, optionally followed by ::node"
    path = ROOT / selector.split("::", 1)[0]
    if not path.is_file() or not path.resolve().is_relative_to(ROOT / "tests"):
        return "TEST names a file that does not exist under tests/"
    return None


def main(arguments: list[str]) -> int:
    validate_only = arguments[:1] == ["--validate-only"]
    if validate_only:
        arguments = arguments[1:]
    if len(arguments) != 1:
        print("error: expected exactly one selector", file=sys.stderr)
        return 2
    selector = arguments[0]
    error = validation_error(selector)
    if error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if validate_only:
        return 0

    counter = ExecutionCounter()
    code = int(pytest.main(["--rootdir", str(ROOT), str(ROOT / selector)], plugins=[counter]))
    if code == 0 and counter.executed == 0:
        print("error: no test ran", file=sys.stderr)
        return 5
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
