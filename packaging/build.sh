#!/bin/sh
# Make dist/Whisp-<version>-arm64.dmg: packaging/build.sh
set -eu
cd "$(dirname "$0")/.."

uv run --group package pyinstaller packaging/Whisp.spec --noconfirm --clean --log-level WARN

app=dist/Whisp.app
codesign --verify --deep --strict "$app"
version=$(plutil -extract CFBundleShortVersionString raw "$app/Contents/Info.plist")
dmg=dist/Whisp-$version-$(uname -m).dmg

# The DMG shows the app next to a shortcut to Applications, to drag it there.
contents=$(mktemp -d)
trap 'rm -rf "$contents"' EXIT
cp -R "$app" "$contents"
ln -s /Applications "$contents/Applications"
hdiutil create -quiet -ov -volname Whisp -srcfolder "$contents" -format UDZO "$dmg"
echo "Made $dmg"
