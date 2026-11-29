#!/usr/bin/env python3
"""Build one boot-animation module variant from the source clip.

Example:
    tools/build_module.py --slug cyan --accent 04CECE \
        --name "Arch Boot Animation - Cyan" --version v1.2 --code 3
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=os.path.join(ROOT, "lv_0_20261129115101.mp4"))
    ap.add_argument("--accent", default="FE6B5F")
    ap.add_argument("--slug", default="red")
    ap.add_argument("--name", default="Arch Boot Animation (begonia)")
    ap.add_argument("--version", default="v1.2")
    ap.add_argument("--code", default="3")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=2340)
    ap.add_argument("--fps", type=int, default=60)
    args = ap.parse_args()

    frames_dir = os.path.join(ROOT, f"frames-{args.slug}")
    subprocess.run(
        [sys.executable, os.path.join(ROOT, "tools", "make_frames.py"),
         args.source, frames_dir,
         "--width", str(args.width), "--height", str(args.height),
         "--accent", args.accent],
        check=True,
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
                f"id=arch_bootanim_begonia\n"
                f"name={args.name}\n"
                f"version={args.version}\n"
                f"versionCode={args.code}\n"
                f"author=lol\n"
                f"description=Arch Linux logo boot animation, {args.width}x{args.height} "
                f"@ {args.fps}fps, sharpened redraw ({args.slug}, #{args.accent.upper()}). "
                f"Built for Redmi Note 8 Pro (begonia); installs to "
                f"/system/product/media and /system/media.\n"
            )

        frames = sorted(f for f in os.listdir(frames_dir) if f.endswith(".png"))
        if not frames:
            raise SystemExit("no frames rendered")
        ba = os.path.join(mod, "system", "product", "media", "bootanimation.zip")
        with zipfile.ZipFile(ba, "w", zipfile.ZIP_STORED) as z:
            z.writestr("desc.txt", f"{args.width} {args.height} {args.fps}\nc 0 0 part0\n")
            for fn in frames:
                z.write(os.path.join(frames_dir, fn), "part0/" + fn)
        shutil.copyfile(ba, os.path.join(mod, "system", "media", "bootanimation.zip"))
        shutil.copyfile(ba, os.path.join(mod, "system", "media", "bootanimation-dark.zip"))

        out = os.path.join(ROOT, f"ArchBootAnimation-begonia-{args.slug}-{args.version}.zip")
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


if __name__ == "__main__":
    main()
