#!/usr/bin/env python3
"""Exercise Lope's Pelt hook with the exact packaged Linux shell."""
import argparse
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
NAME = "pelt-0.2.0-1.payload.tar"
LENGTH = 3197440
PAYLOAD = "7d272577bbb9f95a2cbf0d70268f6c84deafea09770826cdebbdc32bb771f87c"
PELT = "44178ed98d3bd144955c92307d7c568821f5ed5e6d91524f04d93f51812a0869"
VERSION = b"pelt 0.2.0\n"
URL = f"https://pkg.lupp.us/pax/targets/{PAYLOAD}.{NAME}"


def verified_member(payload):
    if len(payload) != LENGTH or hashlib.sha256(payload).hexdigest() != PAYLOAD:
        raise ValueError("package payload length or digest differs")
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:") as tar:
        members = [m for m in tar if m.name == "bin/pelt"]
        if len(members) != 1 or not members[0].isfile() or members[0].size != 2701336:
            raise ValueError("package does not contain one regular bin/pelt at the expected size")
        with tar.extractfile(members[0]) as src:
            binary = src.read()
    if hashlib.sha256(binary).hexdigest() != PELT:
        raise ValueError("packaged pelt executable digest differs")
    return binary


def smoke(args):
    if args.payload:
        with args.payload.open("rb") as src:
            data = src.read(LENGTH + 1)
    else:
        with urllib.request.urlopen(URL, timeout=20) as src:
            data = src.read(LENGTH + 1)
    binary = verified_member(data)
    with tempfile.TemporaryDirectory(prefix="lope-packaged-pelt-") as scratch:
        d = Path(scratch)
        pelt = d / "pelt"
        pelt.write_bytes(binary)
        pelt.chmod(0o755)
        env = {**os.environ, "HOME": scratch, "SHELL": "/bin/sh", "LC_ALL": "C", "TMPDIR": scratch}
        p = subprocess.run([pelt, "--version"], env=env, capture_output=True, timeout=10, cwd=d)
        if p.returncode or p.stdout != VERSION or p.stderr:
            raise ValueError(f"unexpected packaged pelt version/status: {p.stdout!r}, {p.stderr!r}, {p.returncode}")
        print(f"PASS packaged-pelt-identity 0.2.0-1 sha256={PELT}", flush=True)
        expect = ROOT / "tests/hooks/expected.tsv"
        report = d / "smoke.tsv"
        subprocess.run([sys.executable, "-I", ROOT / "tools/hook-sessions", "--tool", f"lope={args.lope.resolve(strict=True)}",
                        "--shells", "pelt", "--pelt", pelt, "--fzf", "", "--expect", expect,
                        "--report", report, "--logs", args.logs.resolve()], env=env, cwd=d, check=True, timeout=180)
        want = {
            line for line in expect.read_text().splitlines()
            if line.startswith("lope\tpelt\t") and not line.startswith("lope\tpelt\tfzf\t")
        }
        got = report.read_text().splitlines()
        if not want or len(got) != len(want) or set(got) != want:
            raise ValueError("missing, duplicate or unexpected Pelt rows")
        print(f"PASS packaged-pelt-hooks rows={len(want)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--payload", type=Path)
    mode.add_argument("--fetch", action="store_true")
    parser.add_argument("--lope", required=True, type=Path)
    parser.add_argument("--logs", required=True, type=Path)
    try:
        smoke(parser.parse_args())
    except (ValueError, OSError, tarfile.TarError, subprocess.SubprocessError) as error:
        sys.exit(f"FAIL packaged-pelt-hooks: {error}")


if __name__ == "__main__":
    main()
