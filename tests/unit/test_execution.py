import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.services.execution import run_generated_test


def fake_run(xml: str):  # type: ignore[no-untyped-def]
    def run(command: list[str], **kwargs: object) -> SimpleNamespace:
        report_arg = next(item for item in command if item.startswith("--junitxml="))
        Path(report_arg.split("=", 1)[1]).write_text(xml, encoding="utf-8")
        assert kwargs["cwd"] and kwargs["env"] and kwargs["timeout"] == 3
        return SimpleNamespace(stderr="", stdout="")

    return run


@pytest.mark.parametrize(
    "xml,status",
    [
        ("<testsuites><testsuite><testcase time='0.01'/></testsuite></testsuites>", "passed"),
        (
            "<testsuites><testsuite><testcase time='0.02'><failure>assertion</failure></testcase></testsuite></testsuites>",
            "failed",
        ),
        (
            "<testsuites><testsuite><testcase time='0'><skipped message='manual'/></testcase></testsuite></testsuites>",
            "skipped",
        ),
    ],
)
def test_execution_outcomes(monkeypatch: pytest.MonkeyPatch, xml: str, status: str) -> None:
    monkeypatch.setattr(subprocess, "run", fake_run(xml))
    outcome = run_generated_test("def test_ok(): pass", "https://example.com", 3)
    assert outcome.status == status


def test_execution_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    def timeout(*args: object, **kwargs: object) -> None:
        raise subprocess.TimeoutExpired("pytest", 3)

    monkeypatch.setattr(subprocess, "run", timeout)
    assert (
        run_generated_test("def test_ok(): pass", "https://example.com", 3).error
        == "Execution timed out"
    )


def test_execution_missing_report(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        subprocess, "run", lambda *args, **kwargs: SimpleNamespace(stderr="no report", stdout="")
    )
    assert run_generated_test("def test_ok(): pass", "https://example.com", 3).status == "failed"
