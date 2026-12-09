#!/usr/bin/env bash
# ==============================================================================
# SYNAX Sovereign Core LLM Server — One-Command Ubuntu/Debian VPS Installer
# Usage:
#   sudo SYNAX_DOMAIN=llm.synaxcode.com bash install_server.sh
# Optional overrides:
#   SYNAX_BASE_MODEL=qwen2.5:7b   # auto-detected from RAM/VRAM if omitted
#   SYNAX_LLM_MODEL=synax-core
# ==============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Lütfen root/sudo ile çalıştırın: sudo SYNAX_DOMAIN=llm.synaxcode.com bash install_server.sh"
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOMAIN="${SYNAX_DOMAIN:-llm.synaxcode.com}"
MODEL_NAME="${SYNAX_LLM_MODEL:-synax-core}"
INSTALL_DIR="/opt/synax-llm"
ENV_DIR="/etc/synax-llm"

# 1. Auto-detect RAM & GPU VRAM to choose the best open-weights base model
TOTAL_RAM_GB="$(awk '/MemTotal/ {printf "%d", $2/1024/1024}' /proc/meminfo)"
GPU_VRAM_GB=0
if command -v nvidia-smi >/dev/null 2>&1; then
  GPU_VRAM_GB="$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -n1 | awk '{printf "%d", $1/1024}')"
fi

if [[ -n "${SYNAX_BASE_MODEL:-}" ]]; then
  BASE_MODEL="${SYNAX_BASE_MODEL}"
elif (( GPU_VRAM_GB >= 40 )); then
  # SYNAX Core 3.0 Ultra (A100 / L40S / A6000): 27B Multimodal Vision + 140+ languages at sub-second speed
  BASE_MODEL="gemma3:27b"
elif (( GPU_VRAM_GB >= 20 )); then
  # SYNAX Core 3.0 Pro (RTX 4090 / 3090 24GB): 27B Multimodal Vision
  BASE_MODEL="gemma3:27b"
elif (( GPU_VRAM_GB >= 12 )); then
  # SYNAX Core 3.0 GPU (RTX 4070 / L4 / T4): 12B Multimodal Vision
  BASE_MODEL="gemma3:12b"
elif (( TOTAL_RAM_GB >= 12 )); then
  BASE_MODEL="gemma3:12b"
elif (( TOTAL_RAM_GB >= 6 )); then
  BASE_MODEL="gemma3:4b"
else
  BASE_MODEL="gemma3:1b"
fi

echo "==> Sunucu tespiti: RAM=${TOTAL_RAM_GB}GB, GPU_VRAM=${GPU_VRAM_GB}GB -> Temel model: ${BASE_MODEL}"

# 2. System packages + Ollama + Caddy
apt-get update -y
apt-get install -y curl python3 ca-certificates gnupg debian-keyring debian-archive-keyring apt-transport-https

if ! command -v ollama >/dev/null 2>&1; then
  echo "==> Ollama kuruluyor..."
  curl -fsSL https://ollama.com/install.sh | sh
fi
systemctl enable --now ollama

echo "==> Temel model indiriliyor: ${BASE_MODEL}"
ollama pull "${BASE_MODEL}"

# 3. Build custom SYNAX-Core model from Modelfile
mkdir -p "${INSTALL_DIR}" "${ENV_DIR}" /var/lib/synax-llm
chmod 755 /var/lib/synax-llm
cp "${SCRIPT_DIR}/server.py" "${INSTALL_DIR}/server.py"
chmod 755 "${INSTALL_DIR}/server.py"
sed "s|__BASE_MODEL__|${BASE_MODEL}|g" "${SCRIPT_DIR}/Modelfile.synax-core" > "${INSTALL_DIR}/Modelfile"
echo "==> Özel '${MODEL_NAME}' çekirdek modeli derleniyor..."
ollama create "${MODEL_NAME}" -f "${INSTALL_DIR}/Modelfile"

# 4. Generate persistent secret API key if not already present
if [[ ! -f "${ENV_DIR}/env" ]]; then
  API_KEY="sx_sov_$(python3 -c 'import secrets; print(secrets.token_hex(24))')"
  cat > "${ENV_DIR}/env" <<EOF
SYNAX_LLM_HOST=127.0.0.1
SYNAX_LLM_PORT=8088
SYNAX_LLM_ENGINE=ollama
SYNAX_LLM_MODEL=${MODEL_NAME}
SYNAX_LLM_API_KEY=${API_KEY}
SYNAX_LLM_RPM=30
SYNAX_LLM_TIMEOUT=120
SYNAX_CALIBRATION_FILE=/var/lib/synax-llm/calibration_memory.jsonl
EOF
  chmod 600 "${ENV_DIR}/env"
else
  API_KEY="$(grep '^SYNAX_LLM_API_KEY=' "${ENV_DIR}/env" | cut -d= -f2-)"
fi

# 5. Install systemd service for SYNAX Sovereign Gateway
cat > /etc/systemd/system/synax-llm.service <<EOF
[Unit]
Description=SYNAX Sovereign Core LLM Gateway
After=network-online.target ollama.service
Wants=ollama.service

[Service]
Type=simple
EnvironmentFile=${ENV_DIR}/env
ExecStart=/usr/bin/python3 ${INSTALL_DIR}/server.py
Restart=always
RestartSec=3
NoNewPrivileges=true
ProtectSystem=strict
ReadWritePaths=/tmp /var/lib/synax-llm

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now synax-llm.service

# 6. Install Caddy for automatic Let's Encrypt HTTPS on DOMAIN
if ! command -v caddy >/dev/null 2>&1; then
  echo "==> Caddy HTTPS ters vekili kuruluyor..."
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | tee /etc/apt/sources.list.d/caddy-stable.list >/dev/null
  apt-get update -y
  apt-get install -y caddy
fi

sed "s|__DOMAIN__|${DOMAIN}|g" "${SCRIPT_DIR}/Caddyfile" > /etc/caddy/Caddyfile
systemctl enable --now caddy
systemctl reload caddy

# 7. Firewall (UFW if available)
if command -v ufw >/dev/null 2>&1; then
  ufw allow 22/tcp >/dev/null 2>&1 || true
  ufw allow 80/tcp >/dev/null 2>&1 || true
  ufw allow 443/tcp >/dev/null 2>&1 || true
fi

echo ""
echo "=============================================================================="
echo "SYNAX SOVEREIGN CORE LLM SUNUCUSU HAZIR!"
echo "=============================================================================="
echo "Saglik testi (yerel): curl -s http://127.0.0.1:8088/healthz"
echo ""
echo "chat.synaxcode.com -> Kurucu -> Korteks -> Providers Vault alanina girilecekler:"
echo "  self_hosted_llm_url   : https://${DOMAIN}/v1/chat/completions"
echo "  self_hosted_llm_model : ${MODEL_NAME}"
echo "  self_hosted_llm_key   : ${API_KEY}"
echo "=============================================================================="
