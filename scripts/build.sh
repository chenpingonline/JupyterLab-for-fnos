#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
arch=${1:-x86_64}
case "$arch" in
    x86_64) platform=x86; docker_arch=amd64; wheel_arch=x86_64; cache=build/wheels ;;
    arm64)  platform=arm; docker_arch=arm64; wheel_arch=aarch64; cache=build/wheels-arm64 ;;
    *) echo "Usage: $0 [x86_64|arm64]" >&2; exit 2 ;;
esac
version=$(sed -n 's/^version=//p' packaging/jupyterlab/manifest)
stage=$(mktemp -d "${TMPDIR:-/tmp}/jupyterlab-fpk.XXXXXXXX")
trap 'rm -rf "$stage"' EXIT
mkdir -p "$cache" dist
tar -C packaging/jupyterlab --exclude=.DS_Store --exclude=__pycache__ --exclude='*.pyc' -cf - . | tar -C "$stage" -xf -
sed "s/^platform=.*/platform=$platform/" packaging/jupyterlab/manifest > "$stage/manifest"
mkdir "$stage/app/wheels"
stage_wheels() {
python3 - "$stage/app/wheels" "$cache" "$wheel_arch" <<'PY'
import hashlib
import re
import shutil
import sys
from pathlib import Path
destination, cache = map(Path, sys.argv[1:3])
arch = sys.argv[3]

def matches_arch(wheel):
    tags = wheel.stem.rsplit("-", 1)[1].split(".")
    return any(tag == "any" or (tag.startswith("manylinux") and tag.endswith("_" + arch)) for tag in tags)

lock = Path("requirements.lock").read_text()
for name, version, hashes in re.findall(r"^([\w.-]+)==([^ ]+) ((?:[^\n]*\\\n)*[^\n]*)", lock, re.M):
    prefix = name.replace("-", "_") + "-" + version + "-"
    matches = [w for w in cache.glob(prefix + "*.whl")
               if matches_arch(w) and hashlib.sha256(w.read_bytes()).hexdigest() in hashes]
    if len(matches) != 1:
        raise SystemExit(f"Expected one locked {arch} wheel for {name} {version}, found {len(matches)}")
    shutil.copyfile(matches[0], destination / matches[0].name)
PY
}
if ! stage_wheels; then
# Cache the validated target wheels locally. The build container only runs on the developer machine.
docker run --rm --platform "linux/$docker_arch" -v "$root:/src" -w /src python:3.12-slim-bookworm \
    python -m pip download --disable-pip-version-check --require-hashes --only-binary=:all: -r requirements.lock -d "$cache"
    stage_wheels
fi
cp requirements.lock "$stage/app/requirements.lock"
printf '%s\n' "$version" > "$stage/app/VERSION"
(cd "$stage" && fnpack build)
mv "$stage/jupyterlab.fpk" "dist/jupyterlab-${version}-${arch}.fpk"
(cd dist && shasum -a 256 "jupyterlab-${version}-${arch}.fpk" > "jupyterlab-${version}-${arch}.fpk.sha256")
