#!/usr/bin/env bash
# ==============================================================================
# SYNAX Chat 2.0 — One-Command VS Code Marketplace & Open VSX Publisher
# Usage:
#   VSCE_PAT=<azure_devops_pat> bash publish_marketplace.sh
#   OVSX_PAT=<open_vsx_token>   bash publish_marketplace.sh
# ==============================================================================
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

VERSION="$(node -p "require('./package.json').version")"
VSIX="synax-vscode-chat-${VERSION}.vsix"

echo "==> Packaging ${VSIX}..."
npx --yes @vscode/vsce package --allow-star-activation --allow-missing-repository --no-dependencies -o "${VSIX}"

if [[ -n "${VSCE_PAT:-}" ]]; then
  echo "==> Publishing to Visual Studio Marketplace..."
  npx --yes @vscode/vsce publish --packagePath "${VSIX}" -p "${VSCE_PAT}"
else
  echo "INFO: Set VSCE_PAT=<token> to publish to Visual Studio Marketplace (marketplace.visualstudio.com)."
fi

if [[ -n "${OVSX_PAT:-}" ]]; then
  echo "==> Publishing to Open VSX Registry (Cursor / Windsurf / Antigravity)..."
  npx --yes ovsx publish "${VSIX}" -p "${OVSX_PAT}"
else
  echo "INFO: Set OVSX_PAT=<token> to publish to Open VSX (open-vsx.org)."
fi

echo "==> Done: ${VSIX}"
