#!/usr/bin/env python3
"""Build Wildbark's playbook with the playbook engine.

    python3 scripts/build_pb.py /path/to/wildbark-kit

Everything brand-specific is in the kit (system/playbook-site.yaml). The engine is in engine/playbook.
"""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
kit = sys.argv[1] if len(sys.argv) > 1 else str(ROOT.parent / "wildbark-kit")
sys.exit(subprocess.call([sys.executable, str(ROOT / "engine/playbook/build.py"), "--kit", kit, "--out", str(ROOT / "site/playbook"),
                          "--images", str(ROOT / "site/img"), "--local-images", str(ROOT / "src/playbook/img")]))
