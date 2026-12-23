"""agentcore must stay independent of any web framework, database layer or application."""

import ast
import subprocess
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src" / "agentcore"
ALLOWED = {"agentcore", "langgraph", "pydantic"}


@pytest.mark.parametrize("path", sorted(SRC.rglob("*.py")), ids=lambda p: str(p.relative_to(SRC)))
def test_imports_are_limited(path):
    allowed = sys.stdlib_module_names | ALLOWED | ({"httpx"} if path.parent.name == "providers" else set())
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, "use absolute imports so this check can read them"
            names = [node.module]
        else:
            continue
        for name in names:
            assert name.split(".")[0] in allowed, name


def test_importing_every_module_loads_no_framework_or_application():
    modules = sorted(
        ".".join(("agentcore", *p.relative_to(SRC).with_suffix("").parts)).removesuffix(".__init__")
        for p in SRC.rglob("*.py")
    )
    code = (
        "import sys, importlib\n"
        f"[importlib.import_module(m) for m in {modules!r}]\n"
        "print(sorted({m.split('.')[0] for m in sys.modules} & {'app', 'fastapi', 'sqlalchemy'}))\n"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "[]"
