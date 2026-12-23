import re
import subprocess
import sys
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"


def fenced_blocks(language: str) -> list[str]:
    text = README.read_text(encoding="utf-8")
    return re.findall(rf"^```{language}\n(.*?)^```$", text, flags=re.DOTALL | re.MULTILINE)


def test_quickstart_prints_the_documented_output(tmp_path):
    # Exactly one of each, so a new snippet cannot be added without being checked.
    (code,) = fenced_blocks("python")
    (expected,) = fenced_blocks("text")
    script = tmp_path / "quickstart.py"
    script.write_text(code, encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(script)], cwd=tmp_path, capture_output=True, text=True, timeout=60
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout == expected
