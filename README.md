# Arch Boot Animation — begonia (1080×2340)

[![Build boot animation](https://github.com/pacman-Sy/arch-bootanimation-begonia/actions/workflows/build.yml/badge.svg)](https://github.com/pacman-Sy/arch-bootanimation-begonia/actions/workflows/build.yml)

Magisk / KernelSU / APatch module that replaces the boot animation with a sharp
redraw of the Arch Linux logo clip (`lv_0_20261129115101.mp4`).

- Resolution: **1080 × 2340** (Redmi Note 8 Pro / begonia, portrait)
- Frame rate: **60 fps**, 61 frames, seamless 1-second loop
- Format: lossless PNG frames, flat white + accent color
- Installs to **`/system/product/media/bootanimation.zip`** (Android 11+ path;
  `/product` is a symlink to `/system/product` on this ROM)
- Also installs `/system/media/bootanimation.zip` and `bootanimation-dark.zip`
  for MIUI / older ROMs

## Variants

All variants use the same module id, so installing one **replaces** the previous
one — install only one at a time.

| Zip | Accent color |
| --- | --- |
| `ArchBootAnimation-begonia-v1.1.zip` | coral red `#FE6B5F` (original) |
| `ArchBootAnimation-begonia-black-v1.2.zip` | pitch black `#000000` |
| `ArchBootAnimation-begonia-cyan-v1.2.zip` | light cyan `#04CECE` |

With the black variant the logo wipes to black-on-black, so it disappears into
the background for half of the loop and then wipes back in white.

## Files

| File | Purpose |
| --- | --- |
| `module/` | Unpacked module source |
| `frames/` | Red variant's 61 rendered PNG frames |
| `frames-black/`, `frames-cyan/` | Frames for the other variants |
| `tools/make_frames.py` | Rebuilds frames from the source video (`--accent HEX`) |
| `tools/build_module.py` | Renders frames + packages one variant zip |
| `tools/build_all.py` | Builds several variants from one spec string |
| `tools/gofile_upload.py` | Uploads the built zips to Gofile |
| `.github/workflows/build.yml` | Fully configurable CI builder (build → Gofile → release) |
| `build.sh` | Rebuilds the red variant end-to-end |

## Install

**Magisk:** Magisk app → Modules → *Install from storage* → pick the zip → reboot.

**KernelSU / APatch:** manager → Modules → *Install* → pick the zip → reboot.

Or from a root shell:

```sh
magisk --install-module /path/to/ArchBootAnimation-begonia-v1.1.zip
```

Remove the module to get the stock animation back.

## How the frames were made

The source clip is blurry (low-bitrate 1772×3840 video, ~300 px logo) and shows
the Arch logo with a two-phase horizontal wipe:

```
frames  0-25 : red rises from the bottom (white above, red below)
frames 26-29 : all red
frames 30-56 : white rises from the bottom (red above, white below)
frames 57-60 : all white
```

The logo is ~255 in the red channel in every frame, so the red channel is a
clean alpha mask. `tools/make_frames.py` averages it over all frames, sharpens
the edge around alpha = 0.5, and re-renders the logo at 1080×2340 with flat
white/red. That removes the video's blur and compression artifacts while
keeping the exact shape, position, timing and wipe.

## Notes

- `desc.txt` is `1080 2340 60` / `c 0 0 part0`. Boot animation dimensions are
  always portrait (width × height), so this is correct for the 2340×1080 panel.
- The animation loops until Android finishes booting, then finishes the current
  1-second cycle before exiting (`c`).
- If a MIUI theme applies its own boot animation, switch back to the default
  theme so `/system/product/media/bootanimation.zip` is used.

## Custom builds with GitHub Actions

`.github/workflows/build.yml` is a fully configurable builder. Run it from
**Actions → Build boot animation → Run workflow**; nothing is hardcoded.

| Input | Default | Meaning |
| --- | --- | --- |
| `variants` | `red=FE6B5F,black=000000,cyan=04CECE` | `slug=HEX` or `slug=HEX:Custom Name`, comma separated. Add as many as you want. |
| `version` | `v1.2` | `module.prop` version |
| `version_code` | `3` | `module.prop` versionCode (increase it to upgrade in place) |
| `width` / `height` | `1080` / `2340` | Frame size (portrait) |
| `fps` | `60` | Frame rate |
| `module_id` | `arch_bootanim_begonia` | Keep it stable so installs replace each other |
| `name_prefix` | `Arch Boot Animation` | Variant name becomes `<prefix> - <Slug>` |
| `author` | `lol` | `module.prop` author |
| `source` | `lv_0_20261129115101.mp4` | Source clip in the repo |
| `upload_gofile` | `true` | Upload the zips to Gofile and print links |
| `create_release` | `false` | Create/update a GitHub release with the zips |
| `release_tag` | version | Release tag |

Pushing a `v*` tag builds the defaults, uploads to Gofile and publishes a
release. Every job prints the plan and the Gofile links to the run summary.

### Gofile setup

`upload_gofile` works without credentials, but anonymous uploads can expire.
For uploads that stay in your account:

1. Gofile → *My Profile* → *API token*.
2. Repo → **Settings → Secrets and variables → Actions** → new secret
   `GOFILE_TOKEN`.
3. Optional: `GOFILE_FOLDER` with a Gofile folder id to group the builds.

## Local builds

```sh
# one variant
python3 tools/build_module.py --slug cyan --accent 04CECE \
    --name "Arch Boot Animation - Cyan" --version v1.3 --code 4

# several at once: slug=HEX[:Name], comma separated
python3 tools/build_all.py "lime=A3E635:Arch Lime,sunset=FF7A18" \
    --version v1.3 --code 4 --outdir dist

# upload what you built
python3 tools/gofile_upload.py "dist/*.zip" --token "$GOFILE_TOKEN"
```

## Rebuild

```sh
./build.sh /path/to/source.mp4                       # red variant
tools/build_module.py --slug cyan --accent 04CECE \
    --name "Arch Boot Animation - Cyan" --version v1.2 --code 3
```
