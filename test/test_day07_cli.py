from pathlib import Path
import subprocess
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent

def run_cli(url):
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "scripts.day07_predict",
            "--url",
            url,
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )

def test_cli_returns_probability_and_label():
    result = run_cli("https://www.example.com/")

    assert result.returncode == 0
    assert "钓鱼概率：" in result.stdout
    assert "预测标签：" in result.stdout

def test_cli_reports_invalid_url_without_traceback():
    result = run_cli("ftp://example.com/file")

    assert result.returncode == 1
    assert "输入错误：" in result.stdout
    assert "Traceback" not in result.stdout
