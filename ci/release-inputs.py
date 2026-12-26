#!/usr/bin/env python3
"""Check the source and distribution inputs without a compiler."""
import datetime
import json
from pathlib import Path
import re
import sys


def require(ok, row, reason):
    if not ok:
        sys.exit(f"FAIL {row}: {reason}")


root = Path(__file__).resolve().parents[1]
manifest = re.sub(r"//[^\n]*", "", (root / "src/wolf.pkg").read_text())
version, = re.findall(r'\bversion\s*:\s*"([0-9]+\.[0-9]+\.[0-9]+)"', manifest)
opts = (root / "src/cli/cli.lu").read_text()
cli = re.findall(r'^\s*(?:pub )?fn version\(\) -> str \{\n\s*"([^"\n]+)"\n\}', opts, re.M)
require(cli == [version], "release-version-source", "manifest and CLI version disagree")
require('"lope {version()}"' in opts, "release-version-source", "CLI version format changed")
print(f"PASS release-version-source {version}")

text = (root / "CHANGELOG.md").read_text()
sections = list(re.finditer(r"^## " + re.escape(version) + r"(?: |$)[^\n]*$", text, re.M))
require(len(sections) == 1, "release-notes", "expected one release section")
heading = re.fullmatch(r"## " + re.escape(version) + r" — (\d{4}-\d{2}-\d{2})", sections[0][0])
require(heading, "release-notes", "release section must be dated")
try:
    datetime.date.fromisoformat(heading[1])
except ValueError:
    require(False, "release-notes", "release date is invalid")
notes = re.split(r"^## ", text[sections[0].end():], maxsplit=1, flags=re.M)[0]
require(re.search(r"\bexperimental\b", notes, re.I), "release-notes", "notes must call this release experimental")
print(f"PASS release-notes {heading[1]}")

config = root / ".github/release.json"
require(config.is_file(), "release-config", "missing release configuration")
c = json.loads(config.read_text())
require(c.get("name") == "lope" and c.get("experimental") is True
        and c.get("manifest") == "src/wolf.pkg" and c.get("gate_profile") == "full"
        and c.get("build") == ["tools/build", "--release"]
        and c.get("binaries") == {"lope": "target/release/lope"}
        and c.get("version_args") == ["--version"] and not c.get("version_exemptions"),
        "release-config", "ship exactly one experimental Lope executable with an observed version")
match = re.fullmatch(c.get("version_pattern", ""), f"lope {version}")
require(match and match.groupdict().get("version") == version,
        "release-config", "archive version pattern does not match the CLI")
required = ("README.md", "LICENSE", "LICENSE-TRAINING-DATA", "notices/GUMP", "notices/UNICODE", "notices/WOLF-STD")
require(set(c.get("notices", ())) == set(required[3:]) and "LICENSE-TRAINING-DATA" in c.get("extra_files", ())
        and all((root / f).is_file() and (root / f).stat().st_size > 0 for f in required),
        "release-config", "missing distribution license or notice")
print("PASS release-config single-binary experimental distribution-notices")
