# SYNAX Sovereign Core LLM Server

Kendi sunucunuzda harici API bağımlılığı olmadan çalışan **SYNAX-Core** çekirdek LLM paketi. `sites/api.php` içindeki **Tier-0 (`self_hosted_llm_url`)** mekanizmasına doğrudan bağlanır.

## Önemli Altyapı Notu (Hostinger Paylaşımlı Hosting vs KVM VPS)
- `synaxcode.com` sitelerinin mevcut barındırıldığı **Hostinger Web Hosting (`public_html`)** paylaşımlı PHP/LiteSpeed ortamıdır; root/systemd/GPU erişimi olmadığı için doğrudan LLM motoru çalıştıramaz.
- **Doğru mimari:** `synaxcode.com` ve `chat.synaxcode.com` mevcut Hostinger Web Hosting üzerinde hafif web/API geçidi olarak kalır; çekirdek LLM motoru ayrı bir **Hostinger KVM VPS** (veya GPU sunucusu) üzerinde `llm.synaxcode.com` adresinde 7/24 çalışır.

## Donanım Seçim Rehberi
| Sunucu | RAM / VRAM | Otomatik Seçilen Model | Hız & Kullanım |
|---|---|---|---|
| Hostinger KVM 2 | 8 GB RAM (CPU) | `qwen2.5:3b` | Test / tek kullanıcı (~4-8 tok/s) |
| Hostinger KVM 4 | 16 GB RAM (CPU) | `qwen2.5:7b` | Küçük ekip (~5-10 tok/s) |
| Hostinger KVM 8 | 32 GB RAM (CPU) | `gpt-oss:20b` | Kurucu kullanımı, en iyi CPU seçeneği (hız ölçülmedi) |
| GPU Sunucu (L4 / RTX 4090 / A10G) | 24 GB VRAM | `qwen2.5:32b` | Çoklu kullanıcı, üretim seviyesi (40-80+ tok/s) |

## 3 Adımda Canlı Kurulum

1. **DNS Kaydı:** Hostinger DNS panelinde `llm.synaxcode.com` için `A` kaydını yeni KVM VPS / GPU sunucunuzun IP adresine yönlendirin.
2. **Tek Komut Kurulum (VPS üzerinde):**
   ```bash
   scp -r deploy/sovereign-llm root@<SUNUCU_IP>:/root/sovereign-llm
   ssh root@<SUNUCU_IP> "sudo SYNAX_DOMAIN=llm.synaxcode.com bash /root/sovereign-llm/install_server.sh"
   ```
3. **SYNAX Tier-0 Bağlantısı:** Kurulum sonunda ekrana yazılan 3 değeri `https://chat.synaxcode.com` → **Kurucu → Korteks → Providers Vault** ekranına kaydedin:
   - `self_hosted_llm_url`: `https://llm.synaxcode.com/v1/chat/completions`
   - `self_hosted_llm_model`: `synax-core`
   - `self_hosted_llm_key`: `sx_sov_...`

Bundan sonra gelen tüm sohbet ve uzman ajan istekleri önce kendi **SYNAX Sovereign Server (Tier-0)** motorunuzdan yanıtlanır; sunucu bakımdaysa otomatik yedek hatta geçer.

## Kendi Ağırlıklarınızı Eğitme (QLoRA)
`chat.synaxcode.com` → Kurucu → Korteks üzerinden indirdiğiniz JSONL korpusu ile GPU sunucuda kendi LoRA ağırlıklarınızı eğitebilirsiniz:
```bash
python3 train_lora.py --corpus synax_core_corpus.jsonl --base-model Qwen/Qwen2.5-7B-Instruct --output-dir ./synax-core-lora
```
