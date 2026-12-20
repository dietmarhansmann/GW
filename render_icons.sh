#!/bin/sh
# Rendert die App-Icons aus icons/icon.svg und icons/icon-maskable.svg (headless Chrome).
set -e
cd "$(dirname "$0")"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
TMP="$(mktemp -d)"
render() { # $1 svg, $2 size, $3 output
    printf '<!doctype html><html><body style="margin:0;background:transparent"><img src="%s" width="%s" height="%s" style="display:block"></body></html>' \
        "file://$PWD/$1" "$2" "$2" > "$TMP/page.html"
    "$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
        --default-background-color=00000000 --window-size="$2,$2" \
        --screenshot="$PWD/$3" "file://$TMP/page.html" >/dev/null 2>&1
    echo "erstellt: $3 (${2}px)"
}
render icons/icon.svg 192 icons/icon-192.png
render icons/icon.svg 512 icons/icon-512.png
render icons/icon-maskable.svg 512 icons/icon-maskable-512.png
cp icons/icon-512.png docs/images/gw-tennis-app-icon-neu.png
rm -rf "$TMP"
