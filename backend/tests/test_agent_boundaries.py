"""The modules due to move into agentcore must not depend on the web app, database or settings."""

import ast
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
CORE_CANDIDATES = (
    "app.agents.common.graph",
    "app.integrations.llm.base",
    "app.integrations.llm.openai_compatible",
)
ALLOWED_THIRD_PARTY = {"httpx", "langgraph", "pydantic"}


@pytest.mark.parametrize("module", CORE_CANDIDATES)
def test_direct_imports_are_limited(module):
    tree = ast.parse((BACKEND / Path(*module.split("."))).with_suffix(".py").read_text(encoding="utf-8"))
    imported = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, "use absolute imports so this check can read them"
            imported.append(node.module)
    for name in imported:
        top = name.split(".")[0]
        assert top in sys.stdlib_module_names | ALLOWED_THIRD_PARTY or name in CORE_CANDIDATES, name


def test_importing_them_loads_no_application_or_framework_code():
    code = (
        "import sys\n"
        + "".join(f"import {module}\n" for module in CORE_CANDIDATES)
        + "bad = ('fastapi', 'sqlalchemy', 'app.core', 'app.modules', 'app.db', 'app.rag')\n"
        + "print([m for m in sys.modules if any(m == b or m.startswith(b + '.') for b in bad)])\n"
    )
    result = subprocess.run([sys.executable, "-c", code], cwd=BACKEND, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "[]"
