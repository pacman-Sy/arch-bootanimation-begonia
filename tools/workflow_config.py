#!/usr/bin/env python3
"""Turn workflow inputs into defaults + a build matrix.

Reads env vars (workflow inputs fall back to sensible defaults), prints
`key=value` lines ready for $GITHUB_OUTPUT.

Environment: VARIANTS, VERSION, VERSION_CODE, WIDTH, HEIGHT, FPS, MODULE_ID,
NAME_PREFIX, AUTHOR, SOURCE, UPLOAD_GOFILE, CREATE_RELEASE, RELEASE_TAG,
EVENT_NAME, REF_NAME.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_all import parse_spec  # noqa: E402


def env(name, default=""):
    return (os.environ.get(name) or default).strip()


def as_bool(value, default):
    if value == "":
        return default
    return value.lower() in ("1", "true", "yes", "on")


def main():
    event = env("EVENT_NAME", "workflow_dispatch")
    is_tag = event == "push" and env("REF_NAME", "").startswith("v")

    variants = parse_spec(env("VARIANTS", "red=FE6B5F,black=000000,cyan=04CECE"))
    prefix = env("NAME_PREFIX", "Arch Boot Animation")

    matrix = {
        "include": [
            {
                "slug": slug,
                "accent": accent,
                "name": name or f"{prefix} - {slug.capitalize()}",
            }
            for slug, accent, name in variants
        ]
    }

    version = env("VERSION", "v1.2")
    width = env("WIDTH", "1080")
    height = env("HEIGHT", "2340")
    fps = env("FPS", "60")

    for value, label in ((width, "width"), (height, "height"), (fps, "fps")):
        if not value.isdigit() or int(value) <= 0:
            raise SystemExit(f"invalid {label}: {value!r}")

    out = {
        "matrix": json.dumps(matrix, separators=(",", ":")),
        "variant_count": str(len(matrix["include"])),
        "version": version,
        "version_code": env("VERSION_CODE", "3"),
        "width": width,
        "height": height,
        "fps": fps,
        "module_id": env("MODULE_ID", "arch_bootanim_begonia"),
        "author": env("AUTHOR", "lol"),
        "source": env("SOURCE", "lv_0_20261129115101.mp4"),
        "upload_gofile": str(as_bool(env("UPLOAD_GOFILE"), True)).lower(),
        "create_release": str(as_bool(env("CREATE_RELEASE"), is_tag)).lower(),
        "release_tag": env("RELEASE_TAG") or version,
        "is_tag": str(is_tag).lower(),
    }

    with open(os.environ.get("GITHUB_OUTPUT", "/dev/stdout"), "a") as f:
        for key, value in out.items():
            f.write(f"{key}={value}\n")

    print(f"config: {out['variant_count']} variant(s), {width}x{height}@{fps}, "
          f"{version} (code {out['version_code']}), gofile={out['upload_gofile']}, "
          f"release={out['create_release']}", file=sys.stderr)


if __name__ == "__main__":
    main()
