#!/usr/bin/env python3
"""Build a self-contained macOS `.app` bundle for Synax SMZ App."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def build_macos_app(dest_dir: Path, icon_image: Path | None = None) -> Path:
    repo_root = Path(__file__).resolve().parents[2]
    src_py = repo_root / "src" / "synax" / "smz_folder_app.py"
    if not src_py.exists():
        src_py = Path(__file__).resolve().parent / "smz_folder_app.py"

    app = dest_dir / "Synax SMZ App.app"
    contents = app / "Contents"
    macos = contents / "MacOS"
    res = contents / "Resources"
    if app.exists():
        shutil.rmtree(app)
    macos.mkdir(parents=True, exist_ok=True)
    res.mkdir(parents=True, exist_ok=True)

    shutil.copy2(src_py, res / "smz_folder_app.py")

    if icon_image and icon_image.exists():
        iconset = res / "AppIcon.iconset"
        iconset.mkdir(exist_ok=True)
        base_png = iconset / "icon_512x512.png"
        subprocess.run(["sips", "-s", "format", "png", "-z", "512", "512", str(icon_image), "--out", str(base_png)], check=True, stdout=subprocess.DEVNULL)
        for sz, name in [(16, "icon_16x16.png"), (32, "icon_32x32.png"), (128, "icon_128x128.png"), (256, "icon_256x256.png")]:
            subprocess.run(["sips", "-z", str(sz), str(sz), str(base_png), "--out", str(iconset / name)], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(res / "AppIcon.icns")], check=True)
        shutil.rmtree(iconset)

    (contents / "Info.plist").write_text("""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>Synax SMZ App</string>
  <key>CFBundleDisplayName</key><string>Synax SMZ App</string>
  <key>CFBundleIdentifier</key><string>com.synaxcode.smz.app</string>
  <key>CFBundleVersion</key><string>2.0.0</string>
  <key>CFBundleExecutable</key><string>Synax SMZ App</string>
  <key>CFBundleIconFile</key><string>AppIcon</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>CFBundleDocumentTypes</key>
  <array>
    <dict>
      <key>CFBundleTypeRole</key><string>Viewer</string>
      <key>LSHandlerRank</key><string>None</string>
      <key>LSItemContentTypes</key>
      <array>
        <string>public.item</string>
        <string>public.folder</string>
      </array>
    </dict>
  </array>
</dict>
</plist>
""", encoding="utf-8")

    launcher = macos / "Synax SMZ App"
    swift_src = Path(__file__).resolve().parent / "SynaxSMZHost.swift"
    swiftc = shutil.which("swiftc") or "/Users/o.farukaydin/.swiftly/bin/swiftc"
    if swift_src.exists() and Path(swiftc).exists():
        subprocess.run(
            [swiftc, "-O", "-framework", "AppKit", "-framework", "WebKit", str(swift_src), "-o", str(launcher)],
            check=True,
        )
    else:
        py_bin = sys.executable
        launcher.write_text(f"""#!/bin/bash
export PATH="/Users/o.farukaydin/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
DIR="$(cd "$(dirname "$0")/../Resources" && pwd)"
PY="{py_bin}"
if [ ! -x "$PY" ]; then
  PY="$(command -v python3)"
fi
if curl -sf "http://127.0.0.1:8765/api/list" >/dev/null 2>&1; then
  open "http://127.0.0.1:8765/"
  exit 0
fi
nohup "$PY" "$DIR/smz_folder_app.py" --no-browser --port 8765 >/tmp/synax_smz_app.log 2>&1 </dev/null &
for i in 1 2 3 4 5 6 7 8 9 10; do
  if curl -sf "http://127.0.0.1:8765/api/list" >/dev/null 2>&1; then
    break
  fi
  sleep 0.25
done
open "http://127.0.0.1:8765/"
""", encoding="utf-8")
    os.chmod(launcher, 0o755)
    return app


if __name__ == "__main__":
    out_dir = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else (Path.home() / "Desktop")
    icon = Path(sys.argv[2]).expanduser() if len(sys.argv) > 2 else (Path(__file__).resolve().parent / "synax_smz_app_icon.png")
    built = build_macos_app(out_dir, icon if icon.exists() else None)
    print("Built:", built)
