#!/usr/bin/env python3
"""Upload files to Gofile and print the download links.

Works standalone and inside GitHub Actions. With a token the uploads go to your
Gofile account (so they are kept and manageable); without one they are still
uploaded, but Gofile may expire them sooner.

Examples:
    tools/gofile_upload.py dist/*.zip
    tools/gofile_upload.py dist/*.zip --token "$GOFILE_TOKEN" --folder <id>
    tools/gofile_upload.py dist/*.zip --json-out gofile.json --summary

Environment fallbacks: GOFILE_TOKEN, GOFILE_FOLDER.
"""

import argparse
import glob
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

API = "https://api.gofile.io"
UA = "arch-bootanim-builder/1.0 (+https://github.com)"


def request(url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("User-Agent", UA)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode())


def get_server(token):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    for attempt in range(4):
        try:
            res = request(f"{API}/servers", headers=headers)
            servers = (res.get("data") or {}).get("servers") or []
            if servers:
                return servers[0]["name"]
            raise RuntimeError(f"no servers in response: {res}")
        except (urllib.error.URLError, RuntimeError, ValueError) as e:
            if attempt == 3:
                raise SystemExit(f"could not get a Gofile server: {e}")
            time.sleep(2 * (attempt + 1))


def multipart(fields, files):
    boundary = "----gofile" + uuid.uuid4().hex
    parts = []
    for key, value in fields.items():
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n'
            f"{value}\r\n".encode()
        )
    for key, path in files.items():
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"; '
            f'filename="{os.path.basename(path)}"\r\nContent-Type: {ctype}\r\n\r\n'.encode()
        )
        with open(path, "rb") as fh:
            parts.append(fh.read())
        parts.append(b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return boundary, b"".join(parts)


def upload(path, server, token, folder):
    fields = {}
    if token:
        fields["token"] = token
    if folder:
        fields["folderId"] = folder
    boundary, body = multipart(fields, {"file": path})
    headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    for attempt in range(3):
        try:
            res = request(f"https://{server}.gofile.io/contents/uploadfile",
                          data=body, headers=headers, method="POST")
            if res.get("status") == "ok":
                return res["data"]
            raise RuntimeError(f"status={res.get('status')} {res.get('message', '')}".strip())
        except (urllib.error.URLError, RuntimeError, ValueError) as e:
            if attempt == 2:
                raise SystemExit(f"upload failed for {path}: {e}")
            time.sleep(3 * (attempt + 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="files or globs to upload")
    ap.add_argument("--token", default=os.environ.get("GOFILE_TOKEN", ""),
                    help="Gofile account token (or GOFILE_TOKEN)")
    ap.add_argument("--folder", default=os.environ.get("GOFILE_FOLDER", ""),
                    help="optional Gofile folder id (or GOFILE_FOLDER)")
    ap.add_argument("--json-out", default=None, help="write results as JSON here")
    ap.add_argument("--summary", action="store_true",
                    help="append a markdown table to $GITHUB_STEP_SUMMARY")
    args = ap.parse_args()

    paths = []
    for pattern in args.files:
        matches = sorted(glob.glob(pattern))
        if not matches and os.path.isfile(pattern):
            matches = [pattern]
        if not matches:
            raise SystemExit(f"no files match {pattern!r}")
        paths.extend(p for p in matches if os.path.isfile(p))
    if not paths:
        raise SystemExit("nothing to upload")

    server = get_server(args.token)
    print(f"gofile server: {server}", flush=True)

    results = []
    for path in paths:
        size = os.path.getsize(path)
        print(f"uploading {os.path.basename(path)} ({size} bytes)...", flush=True)
        data = upload(path, server, args.token, args.folder)
        link = data.get("downloadPage") or f"https://gofile.io/d/{data.get('id')}"
        results.append({
            "file": os.path.basename(path),
            "size": size,
            "id": data.get("id"),
            "page": link,
            "direct": data.get("directLink"),
        })
        print(f"  -> {link}", flush=True)

    if args.json_out:
        with open(args.json_out, "w") as f:
            json.dump(results, f, indent=2)
        print(f"wrote {args.json_out}")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if args.summary and summary:
        with open(summary, "a") as f:
            f.write("\n### Gofile\n\n| File | Download |\n| --- | --- |\n")
            for r in results:
                f.write(f"| `{r['file']}` | {r['page']} |\n")


if __name__ == "__main__":
    main()
