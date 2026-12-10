#!/usr/bin/env python3
"""Package editors/vscode-synax-agent-office into a standards-compliant .vsix archive."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXT_DIR = ROOT / "editors" / "vscode-synax-agent-office"
DIST_DIR = ROOT / "dist"


def build_agent_office_vsix() -> Path:
    pkg = json.loads((EXT_DIR / "package.json").read_text(encoding="utf-8"))
    name = pkg["name"]
    version = pkg["version"]
    publisher = pkg["publisher"]
    display = pkg["displayName"]
    desc = pkg["description"]

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    out_vsix = DIST_DIR / f"{name}-{version}.vsix"

    content_types = """<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension=".json" ContentType="application/json"/>
  <Default Extension=".js" ContentType="application/javascript"/>
  <Default Extension=".md" ContentType="text/markdown"/>
  <Default Extension=".svg" ContentType="image/svg+xml"/>
  <Default Extension=".vsixmanifest" ContentType="text/xml"/>
</Types>
"""

    manifest = f"""<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
  <Metadata>
    <Identity Language="en-US" Id="{name}" Version="{version}" Publisher="{publisher}"/>
    <DisplayName>{display}</DisplayName>
    <Description xml:space="preserve">{desc}</Description>
    <Categories>AI,Chat,Other</Categories>
    <Tags>synax,agent-office,multi-agent,ai-agents,vscode</Tags>
  </Metadata>
  <Installation>
    <InstallationTarget Id="Microsoft.VisualStudio.Code"/>
  </Installation>
  <Dependencies/>
  <Assets>
    <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/>
    <Asset Type="Microsoft.VisualStudio.Services.Content.Details" Path="extension/README.md" Addressable="true"/>
  </Assets>
</PackageManifest>
"""

    with zipfile.ZipFile(out_vsix, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("extension.vsixmanifest", manifest)
        for p in sorted(EXT_DIR.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(EXT_DIR)
            if any(part in (".git", "node_modules") for part in rel.parts) or p.name == ".DS_Store" or p.suffix == ".vsix":
                continue
            zf.write(p, f"extension/{rel.as_posix()}")

    print(f"BUILT VSIX: {out_vsix} ({out_vsix.stat().st_size:,} bytes)")
    return out_vsix


if __name__ == "__main__":
    build_agent_office_vsix()
