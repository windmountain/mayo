#!/bin/bash
set -e

# Find OpenSCAD — checks the standard macOS app bundle and PATH
OPENSCAD=""
for candidate in \
    "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD" \
    "openscad"; do
    if [ -x "$candidate" ] || command -v "$candidate" &>/dev/null; then
        OPENSCAD="$candidate"
        break
    fi
done

if [ -z "$OPENSCAD" ]; then
    echo "OpenSCAD not found. Install from https://openscad.org/downloads.html"
    exit 1
fi

DIR="$(cd "$(dirname "$0")" && pwd)"

render() {
    echo "Rendering $1..."
    "$OPENSCAD" -o "$DIR/$2" "$DIR/$1"
    echo "Written: $DIR/$2"
}

render box.scad box.stl
render lid.scad lid.stl
