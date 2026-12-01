#!/bin/sh
# Unduh model Tiny YOLOv3 (Apache-2.0) dan verifikasi checksum.
set -eu

DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
OUT="$DIR/tiny-yolov3-11.onnx"
SHA="f715cc2d99740d22d312777e20d9de2b2ecdc250155be8fd3752ce7e8b823521"
URL="https://github.com/onnx/models/raw/main/validated/vision/object_detection_segmentation/tiny-yolov3/model/tiny-yolov3-11.onnx"

check() {
    [ -f "$1" ] || return 1
    echo "$SHA  $1" | sha256sum -c - >/dev/null 2>&1
}

if check "$OUT"; then
    echo "[cctv] model sudah ada dan checksum cocok: $OUT"
    exit 0
fi

TMP="$OUT.part"
trap 'rm -f "$TMP"' EXIT
echo "[cctv] mengunduh model Tiny YOLOv3..."
curl -fL --retry 3 --connect-timeout 20 -o "$TMP" "$URL"
if ! echo "$SHA  $TMP" | sha256sum -c - >/dev/null 2>&1; then
    echo "[cctv] checksum model tidak cocok" >&2
    exit 1
fi
mv "$TMP" "$OUT"
trap - EXIT
echo "[cctv] model siap: $OUT"
