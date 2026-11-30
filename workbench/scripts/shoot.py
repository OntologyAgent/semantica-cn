#!/usr/bin/env python3
"""Screenshot review of a page of the real application.

Keeps the command feel of the design skill::

    python3 scripts/shoot.py shell --widths 1440,768,390 [--measure]

``shell`` is the shell's landing page; any other name is taken as a page path
(``/projects`` or ``projects``). The work is done by ``scripts/shoot.mjs``:
the application has to be entered with a key first, which a plain headless
Chrome command line cannot do, and widths under 500px need Playwright's real
viewport rather than window flags that produce misleading images.

Output goes to ``workbench/screenshots/`` (not committed). With ``--measure``
the measurement script runs on the same page and widths and fails the command
when it finds an overflow or a covered focus target.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("page", nargs="?", default="shell", help="`shell` for the landing page, otherwise a path such as /projects")
    parser.add_argument("--widths", default="1440,768,390", help="comma-separated viewport widths (default 1440,768,390)")
    parser.add_argument("--state", default=None, help="force a state by its address hash (loading, error, empty, forbidden, offline, not-delivered)")
    parser.add_argument("--measure", action="store_true", help="also run scripts/measure.js and fail on overflow or covered focus")
    args = parser.parse_args(argv)

    if shutil.which("node") is None:
        print("node is required (see workbench/package.json engines)", file=sys.stderr)
        return 2

    path = "/" if args.page in {"shell", "/", "overview"} else args.page if args.page.startswith("/") else f"/{args.page}"
    name = "shell" if path == "/" else path.strip("/").replace("/", "-")
    widths = ",".join(str(width) for width in args.widths.split(",") if width.strip())

    shoot = ["node", str(HERE / "shoot.mjs"), "--name", name, "--path", path, "--widths", widths]
    if args.state:
        shoot += ["--state", args.state]
    result = subprocess.run(shoot, check=False)
    if result.returncode != 0:
        return result.returncode
    if args.measure:
        measure = ["node", str(HERE / "measure.js"), path, "--widths", widths, "--assert"]
        if args.state:
            measure += ["--state", args.state]
        return subprocess.run(measure, check=False).returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
