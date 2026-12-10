#!/usr/bin/env bash
set -euo pipefail
SRC=/mnt/c/OMNIA-LOCAL/omnia2/.tmp-v4-build

install_one() {
  local name=$1 dst=$2 mode=$3 exp=$4
  local src="$SRC/$name" h h2
  if [[ -e "$dst" || -L "$dst" ]]; then
    echo "STOP:DEST_EXISTS:$dst"
    exit 1
  fi
  h=$(sha256sum "$src" | awk '{print $1}')
  if [[ "$h" != "$exp" ]]; then
    echo "STOP:SRC_HASH:$name:$h"
    exit 1
  fi
  # exclusive create via noclobber
  set -o noclobber
  cat "$src" >"$dst"
  set +o noclobber
  chmod "$mode" "$dst"
  if [[ -L "$dst" ]]; then
    echo "STOP:SYMLINK:$dst"
    exit 1
  fi
  if [[ ! -f "$dst" ]]; then
    echo "STOP:NOT_FILE:$dst"
    exit 1
  fi
  h2=$(sha256sum "$dst" | awk '{print $1}')
  if [[ "$h2" != "$exp" ]]; then
    echo "STOP:DST_HASH:$dst:$h2"
    exit 1
  fi
  echo "OK $dst $h2 mode=$mode"
}

install_one g2b_mongo_ro_meta_io_v5_1.py /tmp/g2b_mongo_ro_meta_io_v5_1.py 600 a2288d9e248dae4f74e0c15fff929b6c8a132e45884fcd4ad7c84bb374bfb8c9
install_one g2b_mongo_ro_load_telemetry_v5_1.py /tmp/g2b_mongo_ro_load_telemetry_v5_1.py 600 db6b833334dff3bcca9cedcdf934deb1dc112682d21906e2d17fc6f4885ee4bc
install_one probe_debug_v5_1.sh /tmp/probe_debug_v5_1.sh 700 afac079cc17b645d81232b4efd1b58f593306ebdd846c4daa4e38a8b96d5b06a
echo INSTALL_OK
