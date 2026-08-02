import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ExecutionOutcome:
    status: str
    duration_ms: float
    error: str | None


def run_generated_test(source: str, target_base_url: str, timeout_seconds: int) -> ExecutionOutcome:
    """Run application-generated source using an immutable pytest command."""
    with tempfile.TemporaryDirectory(prefix="aqc-generated-") as directory:
        workdir = Path(directory).resolve()
        test_file = workdir / "test_generated.py"
        report_file = workdir / "report.xml"
        test_file.write_text(source, encoding="utf-8")
        environment = {
            "PATH": os.environ.get("PATH", ""),
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
            "AQC_TARGET_BASE_URL": target_base_url,
            "PYTHONIOENCODING": "utf-8",
        }
        command = [
            sys.executable,
            "-m",
            "pytest",
            str(test_file),
            "-q",
            "--disable-warnings",
            f"--junitxml={report_file}",
        ]
        try:
            completed = subprocess.run(  # noqa: S603 -- fixed allowlisted command
                command,
                cwd=workdir,
                env=environment,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return ExecutionOutcome("failed", timeout_seconds * 1000.0, "Execution timed out")
        if not report_file.exists():
            error = (completed.stderr or completed.stdout or "pytest produced no report")[-1000:]
            return ExecutionOutcome("failed", 0.0, error)
        root = ET.parse(report_file).getroot()  # noqa: S314 -- locally generated XML
        case = root.find(".//testcase")
        if case is None:
            return ExecutionOutcome("failed", 0.0, "pytest report contained no test result")
        duration = float(case.attrib.get("time", "0")) * 1000
        skipped = case.find("skipped")
        failure = case.find("failure")
        error_node = case.find("error")
        failed_node = failure if failure is not None else error_node
        if skipped is not None:
            return ExecutionOutcome(
                "skipped", duration, skipped.attrib.get("message", "Skipped")[:1000]
            )
        if failed_node is not None:
            message = failed_node.text or failed_node.attrib.get("message", "Failed")
            return ExecutionOutcome("failed", duration, message[-1000:])
        return ExecutionOutcome("passed", duration, None)
