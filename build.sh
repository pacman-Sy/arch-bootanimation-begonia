#!/usr/bin/env bash
# Rebuild the boot animation frames + flashable module zip from a source video.
set -euo pipefail

SRC="${1:-$(dirname "$0")/lv_0_20261129115101.mp4}"
ROOT="$(cd "$(dirname "$0")" && pwd)"
W=1080
H=2340
FPS=60

python3 "$ROOT/tools/make_frames.py" "$SRC" "$ROOT/frames" --width "$W" --height "$H"

python3 - "$ROOT" "$W" "$H" "$FPS" <<'PY'
import os, shutil, sys, zipfile

root, w, h, fps = sys.argv[1:5]
frames_dir = os.path.join(root, "frames")
frames = sorted(f for f in os.listdir(frames_dir) if f.endswith(".png"))
assert frames, "no frames in frames/"

# /system/product/media is what Android 11+ ROMs read first (/product is
# usually a symlink to /system/product). /system/media is the MIUI/legacy path.
product_dir = os.path.join(root, "module", "system", "product", "media")
legacy_dir = os.path.join(root, "module", "system", "media")
os.makedirs(product_dir, exist_ok=True)
os.makedirs(legacy_dir, exist_ok=True)

ba = os.path.join(product_dir, "bootanimation.zip")
with zipfile.ZipFile(ba, "w", zipfile.ZIP_STORED) as z:
    # "c" = finish the current loop when boot completes, then exit
    z.writestr("desc.txt", f"{w} {h} {fps}\nc 0 0 part0\n")
    for name in frames:
        z.write(os.path.join(frames_dir, name), "part0/" + name)

shutil.copyfile(ba, os.path.join(legacy_dir, "bootanimation.zip"))
shutil.copyfile(ba, os.path.join(legacy_dir, "bootanimation-dark.zip"))
print(f"bootanimation.zip: {len(frames)} frames, {os.path.getsize(ba)} bytes")

module = os.path.join(root, "module")
mod_zip = os.path.join(root, "ArchBootAnimation-begonia-v1.1.zip")
with zipfile.ZipFile(mod_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for dirpath, _, files in os.walk(module):
        for fn in sorted(files):
            p = os.path.join(dirpath, fn)
            arc = os.path.relpath(p, module)
            info = zipfile.ZipInfo(arc, date_time=(2026, 11, 29, 12, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o755 if arc.endswith(("update-binary", "customize.sh")) else 0o644
            info.external_attr = (0o100000 | mode) << 16
            with open(p, "rb") as f:
                z.writestr(info, f.read())
print(f"module zip: {mod_zip} ({os.path.getsize(mod_zip)} bytes)")
PY
