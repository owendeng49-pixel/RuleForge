from __future__ import annotations

import compileall
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    failures: list[str] = []
    if not compileall.compile_dir(ROOT / "app", quiet=1):
        failures.append("Python source compilation failed")

    js = subprocess.run(["node", "--check", str(ROOT / "app/static/js/app.js")], capture_output=True, text=True)
    if js.returncode != 0:
        failures.append(f"JavaScript syntax failed: {js.stderr.strip()}")

    required = [
        "README.md", "Dockerfile", "compose.yaml", "render.yaml", "LICENSE",
        "docs/ARCHITECTURE.md", "docs/ACCESSIBILITY.md", "docs/TESTING.md",
    ]
    for item in required:
        if not (ROOT / item).exists():
            failures.append(f"Missing required file: {item}")

    if failures:
        for failure in failures:
            print(f"ERROR: {failure}")
        return 1

    print("RuleForge project validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
