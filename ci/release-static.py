#!/usr/bin/env python3
"""Check the static PAX-shaped Lope and a store in a fresh directory."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def require(ok, row, reason):
    if not ok:
        sys.exit(f"FAIL {row}: {reason}")


binary = Path(sys.argv[1]).resolve(strict=True)
manifest = Path(__file__).resolve().parents[1] / "src/wolf.pkg"
version, = re.findall(r'^\s*version:\s*"([^"\n]+)"', manifest.read_text(), re.M)
headers = subprocess.check_output(["readelf", "-hW", "-lW", "-dW", binary], text=True, env={**os.environ, "LC_ALL": "C"})
require(re.search(r"^\s*Class:\s+ELF64$", headers, re.M)
        and re.search(r"^\s*Machine:\s+Advanced Micro Devices X86-64$", headers, re.M)
        and re.search(r"^\s*Type:\s+EXEC\b", headers, re.M)
        and not re.search(r"^\s*INTERP\b|\(NEEDED\)", headers, re.M),
        "static-linkage", "expected x86-64 ET_EXEC without PT_INTERP or DT_NEEDED")
print("PASS static-linkage x86-64 ET_EXEC no-interpreter no-shared-dependencies")

with tempfile.TemporaryDirectory(prefix="lope-static-") as tmp:
    work = Path(tmp)
    project = work / "juniper"
    project.mkdir()
    env = {"HOME": tmp, "SHELL": "/bin/sh", "LC_ALL": "C", "LOPE_DATA_DIR": str(work / "store")}
    for row, argv, want in (
        ("static-version", ["--version"], f"lope {version}\n".encode()),
        ("static-add", ["add", project], b""),
        ("static-query", ["query", "juniper"], os.fsencode(project) + b"\n"),
    ):
        p = subprocess.run([binary, *argv], check=False, capture_output=True, cwd=work, env=env, timeout=10)
        require(p.returncode == 0 and p.stdout == want and p.stderr == b"", row,
                f"unexpected output/status: {p.returncode}, {p.stdout!r}, {p.stderr!r}")
        print(f"PASS {row}")
