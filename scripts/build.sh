#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
version=$(sed -n 's/^version=//p' packaging/jupyterlab/manifest)
stage=$(mktemp -d "${TMPDIR:-/tmp}/jupyterlab-fpk.XXXXXXXX")
trap 'rm -rf "$stage"' EXIT
mkdir -p build/wheels dist
tar -C packaging/jupyterlab --exclude=.DS_Store --exclude=__pycache__ --exclude='*.pyc' -cf - . | tar -C "$stage" -xf -
mkdir "$stage/app/wheels"
stage_wheels() {
python3 - "$stage/app/wheels" <<'PY'
import hashlib
import re
import shutil
import sys
from pathlib import Path
lock = Path("requirements.lock").read_text()
for name, version, hashes in re.findall(r"^([\w.-]+)==([^ ]+) ((?:[^\n]*\\\n)*[^\n]*)", lock, re.M):
    prefix = name.replace("-", "_") + "-" + version + "-"
    matches = [w for w in Path("build/wheels").glob(prefix + "*.whl")
               if hashlib.sha256(w.read_bytes()).hexdigest() in hashes]
    if len(matches) != 1:
        raise SystemExit(f"Expected one locked x86 wheel for {name} {version}, found {len(matches)}")
    shutil.copyfile(matches[0], Path(sys.argv[1]) / matches[0].name)
PY
}
if ! stage_wheels; then
# Cache the validated target wheels locally. The build container only runs on the developer machine.
docker run --rm --platform linux/amd64 -v "$root:/src" -w /src python:3.12-slim-bookworm \
    python -m pip download --disable-pip-version-check --require-hashes --only-binary=:all: -r requirements.lock -d build/wheels
    stage_wheels
fi
cp requirements.lock "$stage/app/requirements.lock"
printf '%s\n' "$version" > "$stage/app/VERSION"
(cd "$stage" && fnpack build --nosign)
mv "$stage/jupyterlab.fpk" "dist/jupyterlab-${version}-x86_64.fpk"
(cd dist && shasum -a 256 "jupyterlab-${version}-x86_64.fpk" > "jupyterlab-${version}-x86_64.fpk.sha256")
