#!/bin/sh
# Pack io44-control for Linux into dist/io44-control-DATE-linux-x86_64.tar.gz: the app (io44-control, the page in a
# window with a tray icon; it finds the io44 package in the folder it sits in), the io44 package, the udev rule, the
# README and the licenses. Python 3 and libusb-1.0 come from the system.
# Run from the repo root after the Linux app is built (app/build/linux.sh, or cargo with CARGO_TARGET_DIR=app/target-u2404).
set -e
STAMP=$(date +%Y%m%d)
APP=${APP:-app/target-u2404/release}
[ -f "$APP/io44-control" ] || { echo "missing $APP/io44-control: run app/build/linux.sh"; exit 1; }
mkdir -p dist
T=$(mktemp -d); D="$T/io44-control"
mkdir -p "$D/licenses"
cp "$APP/io44-control" "$D/"
cp -r io44 udev README.md "$D/"
find "$D/io44" -name __pycache__ -prune -exec rm -rf {} +
cp LICENSE "$D/licenses/io44-control-LICENSE.txt"
python3 tools/third_party.py app/Cargo.toml "$D/licenses/THIRD_PARTY_LICENSES.txt" x86_64-unknown-linux-gnu
tar -C "$T" -czf "dist/io44-control-$STAMP-linux-x86_64.tar.gz" io44-control
rm -rf "$T"
ls -la "dist/io44-control-$STAMP-linux-x86_64.tar.gz"
