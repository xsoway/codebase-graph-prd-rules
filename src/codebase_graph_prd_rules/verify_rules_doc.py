#!/usr/bin/env python3
"""Console entrypoint forwarding to the bundled verify_rules_doc.py validator."""
from __future__ import annotations

import subprocess
import sys

from codebase_graph_prd_rules import skills_dir


def main() -> int:
    script = skills_dir() / "codebase-graph-business-rules" / "scripts" / "verify_rules_doc.py"
    if not script.is_file():
        print(f"missing validator: {script}", file=sys.stderr)
        return 1
    proc = subprocess.run([sys.executable, str(script), *sys.argv[1:]])
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
