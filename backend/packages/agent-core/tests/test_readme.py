"""The README examples must keep working."""

import re
from pathlib import Path

import pytest

README = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
BLOCKS = re.findall(r"^```python([^\n]*)\n(.*?)^```", README, re.MULTILINE | re.DOTALL)


@pytest.mark.parametrize("flags,code", BLOCKS, ids=[f"block{i}" for i in range(len(BLOCKS))])
def test_readme_example(flags, code):
    compiled = compile(code, "README.md", "exec")
    if "no-run" not in flags:  # no-run examples need a real provider
        exec(compiled, {"__name__": "__main__"})


def test_readme_has_examples():
    assert BLOCKS
