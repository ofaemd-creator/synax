#!/bin/sh
# Kullanım: apps/smz-klasor/derle.sh "HEDEF/Synax SMZ App.app"   (macOS 14+, Xcode komut satırı araçları)
set -eu
hedef=$1; [ -e "$hedef" ] && { echo "zaten var, üzerine yazılmaz (içinde dosyalarınız olabilir): $hedef" >&2; exit 1; }
cd "$(dirname "$0")"; g=$(mktemp -d); trap 'rm -rf "$g"' EXIT; u="$g/u.app/Contents"; mkdir -p "$u/MacOS" "$u/Resources"
for m in arm64 x86_64; do swiftc -O -swift-version 5 -parse-as-library -target $m-apple-macos14 Depo.swift Uygulama.swift -o "$g/$m"; done
lipo -create "$g/arm64" "$g/x86_64" -output "$u/MacOS/SynaxSMZ"
SX_CFLAGS="-arch arm64 -arch x86_64 -mmacosx-version-min=14.0" ../../synax build ../../programs/smz.sx -o "$u/MacOS/smz"
swiftc simge.swift -o "$g/simge"; cp simge.png "$g/s.png"; mkdir "$g/s.iconset"
for b in 16 32 128 256 512; do sips -z $b $b "$g/s.png" --out "$g/s.iconset/icon_${b}x$b.png" >/dev/null; sips -z $((b*2)) $((b*2)) "$g/s.png" --out "$g/s.iconset/icon_${b}x$b@2x.png" >/dev/null; done
iconutil -c icns "$g/s.iconset" -o "$u/Resources/simge.icns"
cat > "$u/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>com.synaxcode.smzapp</string><key>CFBundleName</key><string>Synax SMZ App</string><key>CFBundleExecutable</key><string>SynaxSMZ</string>
<key>CFBundlePackageType</key><string>APPL</string><key>CFBundleShortVersionString</key><string>1.0.0</string><key>CFBundleVersion</key><string>1</string><key>CFBundleIconFile</key><string>simge</string>
<key>CFBundleDevelopmentRegion</key><string>tr</string><key>LSMinimumSystemVersion</key><string>14.0</string><key>NSHighResolutionCapable</key><true/>
<key>CFBundleDocumentTypes</key><array><dict><key>CFBundleTypeRole</key><string>Viewer</string><key>LSHandlerRank</key><string>None</string><key>LSItemContentTypes</key><array><string>public.item</string><string>public.folder</string></array></dict></array>
</dict></plist>
P
codesign -s - -f "$u/MacOS/smz" && codesign -s - -f "$g/u.app"
mkdir -p "$(dirname "$hedef")"; ditto "$g/u.app" "$hedef"; "$g/simge" "$g/s.png" "$hedef"; echo "hazır: $hedef"
