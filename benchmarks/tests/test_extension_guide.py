"""Run the examples in docs/extending.md, so the guide cannot drift from the harness."""

import re
from pathlib import Path

GUIDE = Path(__file__).resolve().parents[2] / "docs" / "extending.md"


def fenced_blocks(language: str) -> list[str]:
    text = GUIDE.read_text(encoding="utf-8")
    return re.findall(rf"^```{language}\n(.*?)^```$", text, flags=re.DOTALL | re.MULTILINE)


def test_guide_examples_run_and_print_the_documented_output(capsys):
    # Dataclasses look up their module by name, so give the examples one that exists.
    namespace = {"__name__": __name__}
    for block in fenced_blocks("python"):
        exec(block, namespace)

    (expected,) = fenced_blocks("text")
    assert capsys.readouterr().out == expected

    guide_tests = [value for name, value in namespace.items() if name.startswith("test_")]
    assert len(guide_tests) == 2
    for guide_test in guide_tests:
        guide_test()
