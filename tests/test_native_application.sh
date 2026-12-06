#!/usr/bin/env bash
# Compile/test a scratch checkout; existing SDK/Docker-owned output is untouched.
set -euo pipefail
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
work="$(mktemp -d /tmp/gar-servopet-native-test.XXXXXX)"
trap 'rm -rf -- "$work"' EXIT
python3 - "$repo_root" "$work" <<'PY'
from pathlib import Path
import shutil
import sys
root, output = map(Path, sys.argv[1:])
shutil.copytree(root / 'sources/gar-servo-pet', output / 'app',
                ignore=shutil.ignore_patterns('.git', 'build', '__pycache__'))
shutil.copytree(root / 'hardware', output / 'hardware')
# Match a Linux checkout when the source tree was checked out with CRLF on
# Windows. Normalize only the scratch shell/Make files, never the source tree.
for path in [*(output / 'app').rglob('*.sh'), output / 'app/run', output / 'app/Makefile']:
    path.write_bytes(path.read_bytes().replace(b'\r\n', b'\n'))
PY
if command -v cc >/dev/null 2>&1; then
  make -C "$work/app" check
  "$work/app/build/host/gar-servoctl" --i2c-config "$work/hardware/i2c.csv" \
    --servo-config "$work/hardware/servo-calibration.csv" validate
else
  image="${GAR_BUILD_IMAGE:-gar-build-env:latest}"
  docker image inspect "$image" >/dev/null
  docker run --rm --pull=never --user "$(id -u):$(id -g)" \
    --volume "$work:/work" --workdir /work/app "$image" sh -eu -c '
      make check
      ./build/host/gar-servoctl --i2c-config /work/hardware/i2c.csv \
        --servo-config /work/hardware/servo-calibration.csv validate
    '
fi
