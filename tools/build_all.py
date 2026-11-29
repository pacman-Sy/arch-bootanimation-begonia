#!/usr/bin/env python3
"""Build every variant listed in a compact spec string.

Spec format (comma separated):

    slug=HEX            slug=HEX:Custom Module Name

Examples:
    tools/build_all.py "red=FE6B5F,black=000000,cyan=04CECE" --outdir dist
    tools/build_all.py "lime=A3E635:Arch Lime,sunset=FF7A18" --version v1.3 --code 4

Any other flag is forwarded to tools/build_module.py.
"""

import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_spec(spec):
    out = []
    for raw in spec.split(","):
        raw = raw.strip()
        if not raw:
            continue
        if "=" not in raw:
            raise SystemExit(f"bad variant {raw!r}, expected slug=HEX[:Name]")
        slug, rest = raw.split("=", 1)
        slug = slug.strip()
        accent, _, name = rest.partition(":")
        accent = accent.strip().lstrip("#")
        if not slug or len(accent) != 6:
            raise SystemExit(f"bad variant {raw!r}, expected slug=HEX[:Name]")
        out.append((slug, accent, name.strip() or None))
    if not out:
        raise SystemExit("no variants in spec")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", help='e.g. "red=FE6B5F,cyan=04CECE"')
    ap.add_argument("--outdir", default=os.path.join(ROOT, "dist"))
    args, forwarded = ap.parse_known_args()

    built = []
    for slug, accent, name in parse_spec(args.spec):
        cmd = [sys.executable, os.path.join(ROOT, "tools", "build_module.py"),
               "--slug", slug, "--accent", accent, "--outdir", args.outdir]
        if name:
            cmd += ["--name", name]
        cmd += forwarded
        print(f"=== {slug} (#{accent})" + (f" as {name!r}" if name else ""), flush=True)
        subprocess.run(cmd, check=True)
        built.append(slug)

    print(f"\nbuilt {len(built)} variant(s) into {os.path.abspath(args.outdir)}")


if __name__ == "__main__":
    main()
