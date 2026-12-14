---
name: synax-social-studio
description: Build and operate a self-hosted, multi-platform social media management suite (Instagram, Facebook, TikTok, YouTube, X, LinkedIn) with OAuth token vault, Metricool-style Auto-Pilot card generator, ManyChat Comment-to-DM webhooks, and SmartLinks.
---

# SYNAX Social Studio — Self-Hosted Metricool + ManyChat Alternative

A sovereign, zero-subscription social media studio (`social.synaxcode.com`) built with Python, SQLite, encrypted OAuth token storage, and an isolated publication worker.

## Core Capabilities
- **6-Platform OAuth Hub:** Official Meta Graph / Instagram Business Login, Facebook Pages, YouTube Data API, TikTok Content Posting, X, and LinkedIn connectors.
- **Reliable Publishing State Machine:** `draft → awaiting_approval → scheduled → preparing → publishing → published / failed / uncertain / needs_user_action / cancelled` with lease locking and idempotency boundaries.
- **Auto-Pilot Visual Generator:** Automated `1080×1080` Pillow editorial cards with brand typography and scheduling calendar.
- **ManyChat-Style Comment-to-DM Engine:** Meta webhook listener (`/api/v1/webhooks/meta`) with keyword triggers, cooldown guards, and automated DM responses.
- **SmartLinks Bio Hub:** Clean mobile bio pages (`/u/<handle>`) with click analytics.

## Security & Reliability Rules
1. Never store platform passwords/OTPs — use official OAuth with encrypted-at-rest tokens.
2. Never blindly retry a publish request after a network timeout without reconciling remote checkpoint status first.
3. Keep web API (`synax-social-api`) and background publisher (`synax-social-worker`) as separate systemd processes behind HTTPS reverse proxy (Caddy/Nginx).
