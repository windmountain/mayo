#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

# Update this URL if a newer release is available:
# https://cdimage.ubuntu.com/releases/noble/release/
IMAGE_URL="https://cdimage.ubuntu.com/releases/noble/release/ubuntu-24.04.4-preinstalled-server-arm64+raspi.img.xz"

IMG_XZ="$(basename "$IMAGE_URL")"
BASE_IMG="${IMG_XZ%.xz}"
CACHE_DIR="$SCRIPT_DIR/cache"
OUTPUT="$REPO_ROOT/mayo.img"

mkdir -p "$CACHE_DIR"

if [ ! -f "$CACHE_DIR/$BASE_IMG" ]; then
    if [ ! -f "$CACHE_DIR/$IMG_XZ" ]; then
        echo "Downloading Ubuntu Pi image..." >&2
        curl -L --progress-bar --fail \
            -o "$CACHE_DIR/$IMG_XZ" \
            "$IMAGE_URL"
        if ! xz -t "$CACHE_DIR/$IMG_XZ" 2>/dev/null; then
            rm -f "$CACHE_DIR/$IMG_XZ"
            echo "Error: downloaded file is not a valid xz archive. Check IMAGE_URL in this script." >&2
            exit 1
        fi
    fi
    echo "Decompressing..." >&2
    xz -dk "$CACHE_DIR/$IMG_XZ"
fi

echo "Preparing $OUTPUT..." >&2
cp "$CACHE_DIR/$BASE_IMG" "$OUTPUT"

echo "Building Docker builder image..." >&2
docker build --platform linux/arm64 \
    -t mayo-builder \
    -f "$SCRIPT_DIR/Dockerfile.builder" \
    "$SCRIPT_DIR"

echo "Customizing image..." >&2
docker run --rm --privileged \
    --platform linux/arm64 \
    -v "$OUTPUT:/mayo.img" \
    -v "$REPO_ROOT:/src:ro" \
    mayo-builder \
    /src/pi/build/scripts/build_rootfs.sh

echo "Done. Flash mayo.img with Raspberry Pi Imager, then run bash pi/build_and_flash.sh." >&2
