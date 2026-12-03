#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import io
import json
import sys
import tarfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REGISTRY = "https://registry-1.docker.io"
ACCEPT = ", ".join([
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
])


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def token(repo: str) -> str:
    url = ("https://auth.docker.io/token?service=registry.docker.io&scope="
           + urllib.parse.quote(f"repository:{repo}:pull"))
    with urllib.request.urlopen(url) as r:
        return json.load(r)["token"]


def get(url: str, headers: dict[str, str]):
    for _ in range(5):
        req = urllib.request.Request(url, headers=headers)
        try:
            return OPENER.open(req)
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308):
                url = e.headers["Location"]
                headers = {}
                continue
            raise
    raise SystemExit(f"too many redirects: {url}")


def manifest(repo: str, ref: str, tok: str) -> dict:
    with get(f"{REGISTRY}/v2/{repo}/manifests/{ref}",
             {"Authorization": f"Bearer {tok}", "Accept": ACCEPT}) as r:
        return json.load(r)


def blob(repo: str, digest: str, tok: str, dest: Path) -> None:
    algo, want = digest.split(":", 1)
    if dest.is_file() and hashlib.file_digest(dest.open("rb"), algo).hexdigest() == want:
        print(f"have {digest[:19]}", flush=True)
        return
    h = hashlib.new(algo)
    part = dest.with_suffix(".part")
    with get(f"{REGISTRY}/v2/{repo}/blobs/{digest}", {"Authorization": f"Bearer {tok}"}) as r, \
            part.open("wb") as out:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while chunk := r.read(1 << 20):
            out.write(chunk)
            h.update(chunk)
            done += len(chunk)
        print(f"got  {digest[:19]} {done >> 20} MiB" + (f" of {total >> 20}" if total else ""), flush=True)
    if h.hexdigest() != want:
        part.unlink()
        raise SystemExit(f"digest mismatch for {digest}")
    part.replace(dest)


def main() -> int:
    image, out = sys.argv[1], Path(sys.argv[2])
    name, _, ref = image.partition(":")
    ref = ref or "latest"
    repo = name if "/" in name else f"library/{name}"
    tok = token(repo)

    m = manifest(repo, ref, tok)
    if "manifests" in m:
        pick = next(d for d in m["manifests"]
                    if d.get("platform", {}).get("os") == "linux"
                    and d.get("platform", {}).get("architecture") == "amd64")
        m = manifest(repo, pick["digest"], tok)

    cache = out.parent / (out.name + ".blobs")
    cache.mkdir(parents=True, exist_ok=True)
    cfg_digest = m["config"]["digest"]
    blob(repo, cfg_digest, tok, cache / cfg_digest.replace(":", "_"))
    layers = []
    for layer in m["layers"]:
        d = layer["digest"]
        blob(repo, d, tok, cache / d.replace(":", "_"))
        layers.append(d)

    cfg_name = cfg_digest.split(":", 1)[1] + ".json"
    layer_names = [d.split(":", 1)[1] + ".tar.gz" for d in layers]
    archive_manifest = [{"Config": cfg_name, "RepoTags": [f"docker.io/{name}:{ref}"],
                         "Layers": layer_names}]
    with tarfile.open(out, "w") as tar:
        tar.add(cache / cfg_digest.replace(":", "_"), arcname=cfg_name)
        for d, n in zip(layers, layer_names):
            tar.add(cache / d.replace(":", "_"), arcname=n)
        data = json.dumps(archive_manifest).encode()
        info = tarfile.TarInfo("manifest.json")
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
