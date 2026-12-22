import pytest

from scripts.run_scoped import validation_error


@pytest.mark.parametrize(
    "selector",
    [
        "tests/unit/test_reservations.py",
        "tests/unit/test_reservations.py::test_cancel",
        "tests/unit/test_reservations.py::test_overlap_conflicts[identical]",
    ],
)
def test_valid_selector(selector: str) -> None:
    assert validation_error(selector) is None


@pytest.mark.parametrize(
    "selector",
    [
        "",
        "tests",
        "tests/unit",
        "tests/unit/",
        "tests/unit/test_missing.py",
        "tests/unit/../unit/test_reservations.py",
        "/workspace/tests/unit/test_reservations.py",
        "tests/unit/test_reservations.py tests/unit/test_schemas.py",
        "tests/unit/test_reservations.py;true",
        "tests/unit/test_reservations.py::$(true)",
        "tests/unit/test_reservations.py\n",
        "-k cancel",
        "app/main.py",
    ],
)
def test_rejected_selector(selector: str) -> None:
    assert validation_error(selector) is not None
