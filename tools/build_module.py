#!/usr/bin/env python3
"""Render one boot-animation variant and package it as a flashable module zip.

Every knob is a CLI flag so the GitHub workflow (or a shell loop) can produce
arbitrary color variants without touching the source.

Examples:
    tools/build_module.py --slug cyan --accent 04CECE
    tools/build_module.py --slug emerald --accent 10B981 \
        --name "Arch Boot Animation - Emerald" --version v1.3 --code 4
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(args):
    accent = args.accent.lstrip("#").upper()
    if len(accent) != 6:
        raise SystemExit("--accent must be a 6-digit hex color, e.g. 04CECE")

    name = args.name or f"{args.name_prefix} - {args.slug.capitalize()}"

    frames_dir = args.frames_dir or os.path.join(ROOT, f"frames-{args.slug}")
    if not (args.skip_render and os.path.isdir(frames_dir)):
        subprocess.run(
            [sys.executable, os.path.join(ROOT, "tools", "make_frames.py"),
             args.source, frames_dir,
             "--width", str(args.width), "--height", str(args.height),
             "--accent", accent],
            check=True,
        )

    frames = sorted(f for f in os.listdir(frames_dir) if f.endswith(".png"))
    if not frames:
        raise SystemExit(f"no frames rendered in {frames_dir}")

    description = args.description or (
        f"Arch Linux logo boot animation, {args.width}x{args.height} "
        f"@ {args.fps}fps, sharpened redraw ({args.slug}, #{accent}). "
        f"Installs to /system/product/media and /system/media."
    )

    with tempfile.TemporaryDirectory() as td:
        mod = os.path.join(td, "module")
        shutil.copytree(os.path.join(ROOT, "module"), mod)
        shutil.rmtree(os.path.join(mod, "system", "product"), ignore_errors=True)
        shutil.rmtree(os.path.join(mod, "system", "media"), ignore_errors=True)
        os.makedirs(os.path.join(mod, "system", "product", "media"))
        os.makedirs(os.path.join(mod, "system", "media"))

        with open(os.path.join(mod, "module.prop"), "w") as f:
            f.write(
                f"id={args.id}\n"
                f"name={name}\n"
                f"version={args.version}\n"
                f"versionCode={args.code}\n"
                f"author={args.author}\n"
                f"description={description}\n"
            )

        ba = os.path.join(mod, "system", "product", "media", "bootanimation.zip")
        with zipfile.ZipFile(ba, "w", zipfile.ZIP_STORED) as z:
            z.writestr("desc.txt", f"{args.width} {args.height} {args.fps}\nc 0 0 part0\n")
            for fn in frames:
                z.write(os.path.join(frames_dir, fn), "part0/" + fn)

        shutil.copyfile(ba, os.path.join(mod, "system", "media", "bootanimation.zip"))
        shutil.copyfile(ba, os.path.join(mod, "system", "media", "bootanimation-dark.zip"))

        os.makedirs(args.outdir, exist_ok=True)
        out = os.path.join(
            args.outdir,
            f"{args.file_prefix}-{args.slug}-{args.version}.zip",
        )
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for dirpath, _, files in os.walk(mod):
                for fn in sorted(files):
                    p = os.path.join(dirpath, fn)
                    arc = os.path.relpath(p, mod)
                    info = zipfile.ZipInfo(arc, date_time=(2026, 11, 29, 12, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    mode = 0o755 if arc.endswith(("update-binary", "customize.sh")) else 0o644
                    info.external_attr = (0o100000 | mode) << 16
                    with open(p, "rb") as fh:
                        z.writestr(info, fh.read())

    print(f"module zip: {out} ({os.path.getsize(out)} bytes)")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", default=os.path.join(ROOT, "lv_0_20261129115101.mp4"))
    ap.add_argument("--accent", default="FE6B5F", help="accent color, 6-digit hex")
    ap.add_argument("--slug", default="red", help="short variant name, used in file names")
    ap.add_argument("--name", default=None, help="module name shown in the manager")
    ap.add_argument("--name-prefix", default="Arch Boot Animation",
                    help="used when --name is omitted")
    ap.add_argument("--id", default="arch_bootanim_begonia", help="module id")
    ap.add_argument("--author", default="lol")
    ap.add_argument("--version", default="v1.2")
    ap.add_argument("--code", default="3")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=2340)
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--description", default=None)
    ap.add_argument("--outdir", default=ROOT)
    ap.add_argument("--file-prefix", default="ArchBootAnimation-begonia")
    ap.add_argument("--frames-dir", default=None)
    ap.add_argument("--skip-render", action="store_true",
                    help="reuse --frames-dir if it already contains PNGs")
    build(ap.parse_args())


if __name__ == "__main__":
    main()
