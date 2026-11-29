#!/usr/bin/env python3
"""Rebuild the Arch logo boot animation frames from the source clip.

The source clip (1772x3840, 60 fps) shows the Arch Linux logo on black with a
two-phase horizontal wipe:

    frames  0-25 : red rises from the bottom (white above, red below)
    frames 26-29 : all red
    frames 30-56 : white rises from the bottom (red above, white below)
    frames 57-60 : all white

The logo is ~255 in the red channel in every frame, so the red channel is a
clean alpha mask. We average it over all frames, sharpen the edges, and
re-render the logo at the target resolution with flat white/accent. That
removes the video's blur and compression artifacts while keeping the exact
shape, position, timing and wipe.

Usage: tools/make_frames.py SOURCE.mp4 OUTDIR [--width 1080] [--height 2340]
                                    [--accent FE6B5F]
"""

import argparse
import glob
import os
import subprocess
import tempfile

import numpy as np
from PIL import Image

# Color-boundary row in *source frame* coordinates, measured from the clip.
RED_Y0, RED_SLOPE = 2087.7, 12.9          # red wipe,   frames 0..25
WHITE_Y0, WHITE_SLOPE = 2088.8, 12.27     # white wipe, frames 30..56
WHITE = np.array([255, 255, 255], np.float32)
DEFAULT_ACCENT = "FE6B5F"                  # original coral red
EDGE_SOFTNESS = 2.0                        # px of wipe-boundary antialiasing
MASK_CONTRAST = 2.5                        # edge sharpening around alpha=0.5


def boundary(frame):
    """Return (source row of the color boundary, phase).

    phase 0: white above / red below. phase 1: red above / white below.
    """
    if frame <= 25:
        return RED_Y0 - RED_SLOPE * frame, 0
    if frame < 30:
        return 0.0, 0          # all red
    if frame <= 56:
        return WHITE_Y0 - WHITE_SLOPE * (frame - 30), 1
    return -1000.0, 1          # all white


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("outdir")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=2340)
    ap.add_argument("--accent", default=DEFAULT_ACCENT,
                    help="accent color as hex, e.g. 04CECE or 000000")
    args = ap.parse_args()

    hx = args.accent.lstrip("#")
    if len(hx) != 6:
        raise SystemExit("--accent must be a 6-digit hex color")
    accent = np.array([int(hx[i:i + 2], 16) for i in (0, 2, 4)], np.float32)

    os.makedirs(args.outdir, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", args.video,
             "-fps_mode", "passthrough", os.path.join(td, "f%05d.png")],
            check=True,
        )
        files = sorted(glob.glob(os.path.join(td, "f*.png")))
        if not files:
            raise SystemExit("no frames extracted")

        first = np.asarray(Image.open(files[0]).convert("RGB"), dtype=np.float32)
        sh, sw = first.shape[:2]
        luma = first @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        ys, xs = np.where(luma > 30)
        pad = 12
        crop = (
            max(0, int(xs.min()) - pad), max(0, int(ys.min()) - pad),
            min(sw, int(xs.max()) + pad + 1), min(sh, int(ys.max()) + pad + 1),
        )

        rsum = None
        for path in files:
            r = np.asarray(Image.open(path).convert("RGB").crop(crop),
                           dtype=np.float32)[..., 0]
            rsum = r if rsum is None else rsum + r
        alpha = rsum / (255.0 * len(files))

    m = alpha > 0.5
    ys, xs = np.where(m)
    bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max(), ys.max()
    a = np.clip((alpha - 0.5) * MASK_CONTRAST + 0.5, 0, 1)[by0:by1 + 1, bx0:bx1 + 1]

    sx, sy = args.width / sw, args.height / sh
    wt = round(a.shape[1] * sx)
    ht = round(a.shape[0] * sy)
    mask = np.asarray(
        Image.fromarray((a * 255).astype(np.uint8)).resize((wt, ht), Image.LANCZOS),
        dtype=np.float32,
    ) / 255.0

    gx0, gy0 = crop[0] + bx0, crop[1] + by0
    gx1, gy1 = crop[0] + bx1, crop[1] + by1
    cx, cy = (gx0 + gx1) / 2 * sx, (gy0 + gy1) / 2 * sy
    x0t, y0t = round(cx - wt / 2), round(cy - ht / 2)

    rows = np.arange(ht, dtype=np.float32)
    for frame in range(len(files)):
        y, phase = boundary(frame)
        local = (y - gy0) * ht / (gy1 - gy0 + 1)
        t = np.clip((rows - local) / EDGE_SOFTNESS + 0.5, 0, 1)
        top, bottom = (WHITE, accent) if phase == 0 else (accent, WHITE)
        color = top[None, :] * (1 - t[:, None]) + bottom[None, :] * t[:, None]
        canvas = np.zeros((args.height, args.width, 3), np.float32)
        canvas[y0t:y0t + ht, x0t:x0t + wt] = mask[:, :, None] * color[:, None, :]
        Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).save(
            os.path.join(args.outdir, f"f{frame:05d}.png")
        )

    print(f"rendered {len(files)} frames: logo {wt}x{ht} at ({x0t},{y0t}), "
          f"{args.width}x{args.height}")


if __name__ == "__main__":
    main()
