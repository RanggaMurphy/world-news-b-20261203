#!/usr/bin/env python3
"""Entry point for the make.fun grader (news-image-20261203).

Copies the pre-rendered entry.png into the output directory the grader
provides. Standard library only: no Pillow, no network, no fonts needed.
"""
import os, shutil, sys


def pick_output_dir():
    """Prefer MAKEFUN_OUTPUT_DIR, then MAKEFUN_BOT_DIR, then this folder."""
    for key in ("MAKEFUN_OUTPUT_DIR", "MAKEFUN_BOT_DIR"):
        value = os.environ.get(key)
        if value:
            return value
    return os.path.dirname(os.path.abspath(__file__))


def run():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    if not os.path.isfile(source):
        print("entry.png missing next to main.py", file=sys.stderr)
        return 1
    out_dir = pick_output_dir()
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    shutil.copyfile(source, target)
    os.chmod(target, 0o644)  # grader reads /output as another user: must be 0644
    size = os.path.getsize(target)
    if size > 1048576:
        print("entry.png exceeds 1 MiB (%d bytes)" % size, file=sys.stderr)
        return 1
    print("wrote %s (%d bytes)" % (target, size))
    return 0


if __name__ == "__main__":  # run as a script
    raise SystemExit(run())
