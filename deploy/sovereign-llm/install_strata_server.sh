#!/usr/bin/env bash
# ==============================================================================
# SYNAX × Strata (Niko1221/Strata, MIT) — One-Command Server Installer
# Usage:
#   sudo STRATA_DOMAIN=strata.synaxcode.com bash install_strata_server.sh
# Optional overrides:
#   STRATA_FAMILY=qwen STRATA_MODEL=iq3_xxs STRATA_PORT=8080
# ==============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Lütfen root/sudo ile çalıştırın: sudo STRATA_DOMAIN=strata.synaxcode.com bash install_strata_server.sh"
  exit 1
fi

DOMAIN="${STRATA_DOMAIN:-strata.synaxcode.com}"
STRATA_PORT="${STRATA_PORT:-8080}"
STRATA_ENV_DIR="/etc/synax-strata"
STRATA_USER="${SUDO_USER:-root}"

TOTAL_RAM_GB="$(awk '/MemTotal/ {printf "%d", $2/1024/1024}' /proc/meminfo)"
GPU_VRAM_GB=0
if command -v nvidia-smi >/dev/null 2>&1; then
  GPU_VRAM_GB="$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -n1 | awk '{printf "%d", $1/1024}')"
fi

# Auto-select Strata family & quantization based on server VRAM/RAM
if [[ -n "${STRATA_FAMILY:-}" && -n "${STRATA_MODEL:-}" ]]; then
  FAMILY="${STRATA_FAMILY}"
  MODEL="${STRATA_MODEL}"
elif (( GPU_VRAM_GB >= 24 || TOTAL_RAM_GB >= 32 )); then
  FAMILY="qwen"
  MODEL="iq4_xs"
elif (( GPU_VRAM_GB >= 12 || TOTAL_RAM_GB >= 16 )); then
  FAMILY="qwen"
  MODEL="iq3_xxs"
else
  FAMILY="qwen"
  MODEL="q2_0"
fi

echo "==> Sunucu: RAM=${TOTAL_RAM_GB}GB, GPU_VRAM=${GPU_VRAM_GB}GB -> Strata ${FAMILY}/${MODEL}"

apt-get update -y
apt-get install -y curl python3 ca-certificates gnupg debian-keyring debian-archive-keyring apt-transport-https

if ! command -v strata >/dev/null 2>&1; then
  echo "==> Niko1221/Strata (MIT) kuruluyor..."
  INSTALLER="$(mktemp)"
  curl -fsSL --connect-timeout 15 --max-time 120 https://github.com/Niko1221/Strata/releases/latest/download/install.sh -o "${INSTALLER}"
  sh "${INSTALLER}"
  rm -f "${INSTALLER}"
fi

mkdir -p "${STRATA_ENV_DIR}"
if [[ ! -f "${STRATA_ENV_DIR}/env" ]]; then
  API_KEY="sx_strata_$(python3 -c 'import secrets; print(secrets.token_hex(24))')"
  (umask 077; cat > "${STRATA_ENV_DIR}/env") <<EOF
STRATA_HOST=127.0.0.1
STRATA_PORT=${STRATA_PORT}
STRATA_API_KEY=${API_KEY}
STRATA_FAMILY=${FAMILY}
STRATA_MODEL=${MODEL}
EOF
  chmod 600 "${STRATA_ENV_DIR}/env"
else
  API_KEY="$(grep '^STRATA_API_KEY=' "${STRATA_ENV_DIR}/env" | cut -d= -f2-)"
fi

STRATA_BIN="$(command -v strata)"

cat > /etc/systemd/system/synax-strata.service <<EOF
[Unit]
Description=SYNAX Strata Inference Engine (MIT)
After=network-online.target

[Service]
Type=simple
User=${STRATA_USER}
EnvironmentFile=${STRATA_ENV_DIR}/env
ExecStart=${STRATA_BIN} launch --family ${FAMILY} --model ${MODEL} --access local --port ${STRATA_PORT} --key \${STRATA_API_KEY} --yes --no-tui
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now synax-strata.service

if ! command -v caddy >/dev/null 2>&1; then
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | tee /etc/apt/sources.list.d/caddy-stable.list >/dev/null
  apt-get update -y
  apt-get install -y caddy
fi

cat > /etc/caddy/Caddyfile <<EOF
${DOMAIN} {
    reverse_proxy 127.0.0.1:${STRATA_PORT}
}
EOF
systemctl reload caddy || systemctl restart caddy

echo ""
echo "=================================================================="
echo "✓ Strata Server kuruldu! SynaxCode bağlantısı için değerler:"
echo "  SYNAX_STRATA_URL=https://${DOMAIN}"
echo "  SYNAX_STRATA_KEY=${API_KEY}"
echo "  SYNAX_STRATA_MODEL=${FAMILY}/${MODEL}"
echo "Doğrulama için:"
echo "  strata connect opencode --url http://127.0.0.1:${STRATA_PORT} --key ${API_KEY} --check --output json"
echo "=================================================================="
