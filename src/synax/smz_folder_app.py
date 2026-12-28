#!/usr/bin/env python3
"""
SynaxMagicZIP (SMZ) — Zero-Install Desktop Folder Vault (`src/synax/smz_folder_app.py`)
=====================================================================================
A portable, folder-like compressed archive explorer:
  - Drag & drop files or entire folders directly inside -> zlib L9 compressed in `.smz.zip`
  - Browse folders & subfolders just like a normal desktop folder
  - Instant inline preview (images, SVG, PDF, text, code, JSON, CSV) without extracting
  - 1-click extract (single file, subfolder, or full archive)
  - Zero external dependencies (pure Python 3 stdlib)
"""

from __future__ import annotations

import argparse
import html
import io
import json
import mimetypes
import os
import posixpath
import shutil
import socket
import sys
import tempfile
import threading
import urllib.parse
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_ARCHIVE = Path.home() / "Desktop" / "SMZ_Kasa.smz.zip"
DEFAULT_EXTRACT_DIR = Path.home() / "Desktop" / "SMZ_Cikarilan"


def _norm_inner(path: str) -> str:
    cleaned = posixpath.normpath("/" + path.replace("\\", "/")).lstrip("/")
    if cleaned in ("", "."):
        return ""
    return cleaned


class SMZVaultArchive:
    """Thread-safe `.smz.zip` archive manager with folder tree, streaming preview, and atomic repack."""

    def __init__(self, archive_path: Path | str = DEFAULT_ARCHIVE) -> None:
        self.archive_path = Path(archive_path).expanduser().resolve()
        self._lock = threading.RLock()
        self._ensure_exists()

    def _ensure_exists(self) -> None:
        with self._lock:
            self.archive_path.parent.mkdir(parents=True, exist_ok=True)
            if not self.archive_path.exists():
                with zipfile.ZipFile(self.archive_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9):
                    pass

    def stats(self) -> Dict[str, Any]:
        with self._lock:
            self._ensure_exists()
            raw_total = 0
            comp_total = 0
            file_count = 0
            with zipfile.ZipFile(self.archive_path, "r") as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    file_count += 1
                    raw_total += info.file_size
                    comp_total += info.compress_size
            saved_pct = round((1.0 - (comp_total / raw_total)) * 100.0, 1) if raw_total > 0 else 0.0
            return {
                "archive_name": self.archive_path.name,
                "archive_path": str(self.archive_path),
                "disk_bytes": self.archive_path.stat().st_size,
                "raw_bytes": raw_total,
                "compressed_bytes": comp_total,
                "saved_pct": saved_pct,
                "file_count": file_count,
            }

    def list_dir(self, subpath: str = "") -> Dict[str, Any]:
        prefix = _norm_inner(subpath)
        prefix_slash = (prefix + "/") if prefix else ""
        folders: Dict[str, Dict[str, Any]] = {}
        files: List[Dict[str, Any]] = []

        with self._lock:
            self._ensure_exists()
            with zipfile.ZipFile(self.archive_path, "r") as zf:
                for info in zf.infolist():
                    name = _norm_inner(info.filename)
                    if not name:
                        continue
                    if prefix_slash and not name.startswith(prefix_slash):
                        continue
                    rel = name[len(prefix_slash):]
                    if not rel:
                        continue
                    if "/" in rel:
                        top = rel.split("/", 1)[0]
                        fpath = f"{prefix_slash}{top}"
                        if top not in folders:
                            folders[top] = {
                                "name": top,
                                "path": fpath,
                                "is_dir": True,
                                "raw_bytes": 0,
                                "compressed_bytes": 0,
                                "item_count": 0,
                            }
                        if not info.is_dir():
                            folders[top]["raw_bytes"] += info.file_size
                            folders[top]["compressed_bytes"] += info.compress_size
                            folders[top]["item_count"] += 1
                    elif info.is_dir() or info.filename.endswith("/"):
                        if rel not in folders:
                            folders[rel] = {
                                "name": rel,
                                "path": name,
                                "is_dir": True,
                                "raw_bytes": 0,
                                "compressed_bytes": 0,
                                "item_count": 0,
                            }
                    else:
                        mime, _ = mimetypes.guess_type(rel)
                        ratio = round((1.0 - (info.compress_size / info.file_size)) * 100.0, 1) if info.file_size > 0 else 0.0
                        files.append({
                            "name": rel,
                            "path": name,
                            "is_dir": False,
                            "raw_bytes": info.file_size,
                            "compressed_bytes": info.compress_size,
                            "saved_pct": ratio,
                            "mime": mime or "application/octet-stream",
                        })

        folder_list = sorted(folders.values(), key=lambda x: x["name"].lower())
        for f in folder_list:
            f["saved_pct"] = round((1.0 - (f["compressed_bytes"] / f["raw_bytes"])) * 100.0, 1) if f["raw_bytes"] > 0 else 0.0
        file_list = sorted(files, key=lambda x: x["name"].lower())
        return {
            "cwd": prefix,
            "items": folder_list + file_list,
            "stats": self.stats(),
        }

    def add_bytes(self, entries: List[Tuple[str, bytes]], target_dir: str = "") -> Dict[str, Any]:
        base = _norm_inner(target_dir)
        added = 0
        with self._lock:
            self._ensure_exists()
            existing: Dict[str, bytes] = {}
            with zipfile.ZipFile(self.archive_path, "r") as zin:
                for info in zin.infolist():
                    if not info.is_dir():
                        existing[_norm_inner(info.filename)] = zin.read(info.filename)

            for rel_path, data in entries:
                clean_rel = _norm_inner(rel_path)
                if not clean_rel:
                    continue
                full_inner = f"{base}/{clean_rel}" if base else clean_rel
                existing[full_inner] = data
                added += 1

            tmp = self.archive_path.with_suffix(".tmp.zip")
            with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
                for k, v in sorted(existing.items()):
                    zout.writestr(k, v)
            tmp.replace(self.archive_path)
        return {"added": added, "stats": self.stats()}

    def add_local_paths(self, paths: List[Path], target_dir: str = "") -> Dict[str, Any]:
        entries: List[Tuple[str, bytes]] = []
        for p in paths:
            p = Path(p).expanduser().resolve()
            if not p.exists():
                continue
            if p.is_file():
                entries.append((p.name, p.read_bytes()))
            elif p.is_dir():
                for child in sorted(p.rglob("*")):
                    if child.is_file():
                        rel = f"{p.name}/{child.relative_to(p).as_posix()}"
                        entries.append((rel, child.read_bytes()))
        return self.add_bytes(entries, target_dir=target_dir)

    def read_file_bytes(self, inner_path: str) -> Tuple[bytes, str]:
        target = _norm_inner(inner_path)
        if not target:
            raise FileNotFoundError("Empty path")
        with self._lock:
            with zipfile.ZipFile(self.archive_path, "r") as zf:
                for info in zf.infolist():
                    if _norm_inner(info.filename) == target and not info.is_dir():
                        mime, _ = mimetypes.guess_type(target)
                        return zf.read(info.filename), (mime or "application/octet-stream")
        raise FileNotFoundError(target)

    def extract(self, inner_path: str = "", dest_dir: Path | str = DEFAULT_EXTRACT_DIR) -> Dict[str, Any]:
        target = _norm_inner(inner_path)
        dest = Path(dest_dir).expanduser().resolve()
        dest.mkdir(parents=True, exist_ok=True)
        extracted = 0
        with self._lock:
            with zipfile.ZipFile(self.archive_path, "r") as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    norm = _norm_inner(info.filename)
                    if target and norm != target and not norm.startswith(target + "/"):
                        continue
                    rel_out = Path(norm).name if norm == target else norm
                    out_file = (dest / rel_out).resolve()
                    out_file.relative_to(dest)
                    out_file.parent.mkdir(parents=True, exist_ok=True)
                    out_file.write_bytes(zf.read(info.filename))
                    extracted += 1
        return {"extracted": extracted, "dest_dir": str(dest)}

    def delete(self, inner_path: str) -> Dict[str, Any]:
        target = _norm_inner(inner_path)
        if not target:
            raise ValueError("Cannot delete root.")
        removed = 0
        with self._lock:
            tmp = self.archive_path.with_suffix(".tmp.zip")
            with zipfile.ZipFile(self.archive_path, "r") as zin, zipfile.ZipFile(
                tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
            ) as zout:
                for info in zin.infolist():
                    norm = _norm_inner(info.filename)
                    if norm == target or norm.startswith(target + "/"):
                        removed += 1
                        continue
                    if not info.is_dir():
                        zout.writestr(norm, zin.read(info.filename))
            tmp.replace(self.archive_path)
        return {"removed": removed, "stats": self.stats()}


_UI_HTML = r"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Synax SMZ App — SynaxCode Akıllı Sıkıştırma Programı</title>
  <style>
    :root {
      --bg: #F7FAFB;
      --surface: #FFFFFF;
      --ink: #18323D;
      --muted: #5C727C;
      --line: #DCE6EB;
      --accent: #0F9D92;
      --accent-soft: #E6F7F5;
      --danger: #D94848;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg); color: var(--ink); height: 100vh; display: flex; flex-direction: column;
    }
    header {
      background: var(--surface); border-bottom: 1px solid var(--line);
      padding: 12px 20px; display: flex; align-items: center; justify-content: space-between; gap: 12px;
    }
    .brand { display: flex; align-items: center; gap: 10px; }
    .brand-title { font-size: 15px; font-weight: 700; letter-spacing: -0.01em; }
    .brand-sub { font-size: 11px; color: var(--muted); }
    .stat-pill {
      font-size: 12px; font-weight: 600; color: var(--accent); background: var(--accent-soft);
      padding: 5px 10px; border-radius: 8px; border: 1px solid #BCEAE5;
    }
    .toolbar {
      display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
    }
    button {
      font: inherit; font-size: 12px; font-weight: 600; cursor: pointer;
      border-radius: 8px; padding: 7px 12px; border: 1px solid var(--line);
      background: var(--surface); color: var(--ink); transition: 0.15s;
    }
    button:hover { border-color: #B9CBD4; background: #F1F6F8; }
    button.primary { background: #18323D; color: #FFFFFF; border-color: #18323D; }
    button.primary:hover { opacity: 0.92; }
    button.danger { color: var(--danger); }
    .workspace {
      flex: 1; display: grid; grid-template-columns: 1.25fr 1fr; min-height: 0;
    }
    @media (max-width: 900px) { .workspace { grid-template-columns: 1fr; } }
    .explorer {
      display: flex; flex-direction: column; border-right: 1px solid var(--line); min-height: 0; position: relative;
    }
    .crumbs {
      padding: 10px 18px; background: var(--surface); border-bottom: 1px solid var(--line);
      font-size: 12px; color: var(--muted); display: flex; align-items: center; gap: 6px;
    }
    .crumbs a { color: var(--ink); font-weight: 600; text-decoration: none; cursor: pointer; }
    .drop-banner {
      margin: 12px 16px 6px; padding: 14px; border: 1.5px dashed #9ED8D2; border-radius: 10px;
      background: #F0FAF9; text-align: center; font-size: 12px; color: #165B56; transition: 0.15s;
    }
    .explorer.dragover .drop-banner { background: #D8F5F1; border-color: var(--accent); }
    .list { flex: 1; overflow-y: auto; padding: 8px 16px 20px; }
    .grid {
      display: grid; grid-template-columns: repeat(auto-fill, minmax(132px, 1fr));
      gap: 10px; padding: 12px 16px 20px; overflow-y: auto; flex: 1; align-content: start;
    }
    .tile {
      display: flex; flex-direction: column; align-items: center; text-align: center;
      padding: 12px 8px; border-radius: 10px; border: 1px solid var(--line);
      background: var(--surface); cursor: pointer; transition: 0.14s;
    }
    .tile:hover { border-color: #9ED8D2; background: #F0FAF9; }
    .tile.active { border-color: var(--accent); background: var(--accent-soft); }
    .tile-name {
      font-size: 12px; font-weight: 600; margin-top: 8px; width: 100%;
      overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    }
    .tile-meta { font-size: 10.5px; color: var(--muted); margin-top: 3px; }
    .row {
      display: grid; grid-template-columns: 28px 1fr 110px 72px 120px;
      align-items: center; gap: 8px; padding: 9px 10px; border-radius: 8px;
      border-bottom: 1px solid #EEF3F6; font-size: 13px; cursor: pointer;
    }
    .row:hover { background: #EDF4F7; }
    .row.active { background: var(--accent-soft); }
    .row-name { font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .row-meta { font-size: 11px; color: var(--muted); text-align: right; font-variant-numeric: tabular-nums; }
    .row-actions { display: flex; gap: 4px; justify-content: flex-end; }
    .row-actions button { padding: 4px 8px; font-size: 11px; }
    .preview {
      background: var(--surface); display: flex; flex-direction: column; min-height: 0;
    }
    .preview-head {
      padding: 12px 18px; border-bottom: 1px solid var(--line);
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
    }
    .preview-body {
      flex: 1; overflow: auto; padding: 18px; display: flex; align-items: center; justify-content: center;
    }
    .preview-body img { max-width: 100%; max-height: 100%; border-radius: 8px; border: 1px solid var(--line); }
    .preview-body pre {
      width: 100%; height: 100%; margin: 0; padding: 14px; background: #F7FAFB;
      border: 1px solid var(--line); border-radius: 8px; overflow: auto;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; line-height: 1.5;
      align-self: flex-start;
    }
    .preview-body iframe { width: 100%; height: 100%; border: 1px solid var(--line); border-radius: 8px; }
    .empty { color: var(--muted); font-size: 13px; text-align: center; max-width: 300px; line-height: 1.5; }
    .toast {
      position: fixed; bottom: 18px; right: 18px; background: #18323D; color: #fff;
      padding: 9px 14px; border-radius: 8px; font-size: 12px; font-weight: 600; display: none;
    }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#0F9D92" stroke-width="2">
        <path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z"/>
        <rect x="10" y="11" width="4" height="4" rx="1"/>
      </svg>
      <div>
        <div class="brand-title">Synax SMZ App</div>
        <div class="brand-sub" id="archivePathLabel">Kasa yükleniyor...</div>
      </div>
    </div>
    <div class="toolbar">
      <span class="stat-pill" id="statsBadge">0 dosya</span>
      <button id="viewToggleBtn" onclick="toggleViewMode()">Liste Görünümü</button>
      <input type="file" id="filePicker" multiple hidden />
      <input type="file" id="folderPicker" webkitdirectory directory multiple hidden />
      <button onclick="document.getElementById('filePicker').click()">Dosya Ekle</button>
      <button onclick="document.getElementById('folderPicker').click()">Klasör Ekle</button>
      <button class="primary" onclick="extractPath('')">Tümünü Çıkar (Unzip)</button>
    </div>
  </header>

  <div class="workspace">
    <section class="explorer" id="dropZone">
      <div class="crumbs" id="breadcrumbs"></div>
      <div id="welcomeNotice" style="margin:10px 16px 0;padding:10px 14px;border-radius:10px;border:1px solid var(--line);background:var(--surface);display:flex;align-items:center;justify-content:space-between;gap:12px;">
        <div style="font-size:12px;line-height:1.45;color:var(--ink);">
          <strong>Synax SMZ App</strong> — <strong>SynaxCode</strong> ile yazılmış, kurulum gerektirmeyen akıllı sıkıştırma ve klasör kasası programıdır. Dosya veya klasörleri içine bırakın; küçültün, ön izleyin ve tek tıkla çıkarın.
        </div>
        <button type="button" onclick="document.getElementById('welcomeNotice').style.display='none'" style="padding:4px 8px;font-size:11px;shrink:0;">Gizle</button>
      </div>
      <div class="drop-banner">
        Dosyaları veya bütün klasörleri doğrudan buraya <strong>sürükleyip bırakın</strong> — otomatik sıkıştırılır ve klasör gibi gezilir.
      </div>
      <div class="list" id="itemList"></div>
    </section>

    <section class="preview">
      <div class="preview-head">
        <strong id="previewTitle" style="font-size:13px;">Ön İzleme</strong>
        <div id="previewActions"></div>
      </div>
      <div class="preview-body" id="previewBody">
        <div class="empty">İçeriğini anında görmek için soldan bir dosya seçin veya klasör içine girin.</div>
      </div>
    </section>
  </div>

  <div class="toast" id="toast"></div>

  <script>
    let cwd = '';
    let selectedPath = '';
    let viewMode = localStorage.getItem('smz_view_mode') || 'grid';

    function toggleViewMode() {
      viewMode = (viewMode === 'grid') ? 'list' : 'grid';
      try { localStorage.setItem('smz_view_mode', viewMode); } catch (_) {}
      document.getElementById('viewToggleBtn').textContent = viewMode === 'grid' ? 'Liste Görünümü' : 'Klasör Görünümü';
      loadDir(cwd);
    }

    function fmtBytes(b) {
      if (b < 1024) return b + ' B';
      if (b < 1048576) return (b / 1024).toFixed(1) + ' KB';
      return (b / 1048576).toFixed(2) + ' MB';
    }

    function showToast(msg) {
      const t = document.getElementById('toast');
      t.textContent = msg;
      t.style.display = 'block';
      setTimeout(() => { t.style.display = 'none'; }, 2800);
    }

    async function loadDir(path = '') {
      cwd = path;
      const res = await fetch('/api/list?path=' + encodeURIComponent(cwd));
      const data = await res.json();
      renderStats(data.stats);
      renderBreadcrumbs(data.cwd);
      renderList(data.items);
    }

    function renderStats(st) {
      document.getElementById('archivePathLabel').textContent = st.archive_path;
      document.getElementById('statsBadge').textContent =
        `${st.file_count} dosya · ${fmtBytes(st.raw_bytes)} → ${fmtBytes(st.compressed_bytes)} (%${st.saved_pct} tasarruf)`;
    }

    function renderBreadcrumbs(path) {
      const el = document.getElementById('breadcrumbs');
      el.innerHTML = '';
      const root = document.createElement('a');
      root.textContent = 'Ana Kasa';
      root.onclick = () => loadDir('');
      el.appendChild(root);
      if (!path) return;
      const parts = path.split('/');
      let acc = '';
      for (const p of parts) {
        acc = acc ? acc + '/' + p : p;
        const sep = document.createElement('span');
        sep.textContent = '/';
        el.appendChild(sep);
        const link = document.createElement('a');
        link.textContent = p;
        const target = acc;
        link.onclick = () => loadDir(target);
        el.appendChild(link);
      }
    }

    function renderList(items) {
      const el = document.getElementById('itemList');
      el.className = viewMode === 'grid' ? 'grid' : 'list';
      if (!items.length) {
        el.innerHTML = '<div class="empty" style="margin:48px auto;grid-column:1/-1;">Bu klasör henüz boş. Dosya veya klasör sürükleyip bırakabilirsiniz.</div>';
        return;
      }
      el.innerHTML = '';
      for (const item of items) {
        if (viewMode === 'grid') {
          const tile = document.createElement('div');
          tile.className = 'tile' + (selectedPath === item.path ? ' active' : '');
          const icon = item.is_dir
            ? '<svg width="42" height="42" viewBox="0 0 24 24" fill="#D8F5F1" stroke="#0F9D92" stroke-width="1.6"><path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z"/></svg>'
            : '<svg width="38" height="38" viewBox="0 0 24 24" fill="#F7FAFB" stroke="#5C727C" stroke-width="1.6"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>';
          tile.innerHTML = `
            <div>${icon}</div>
            <div class="tile-name" title="${item.name}">${item.name}</div>
            <div class="tile-meta">${fmtBytes(item.compressed_bytes)} (-%${item.saved_pct})</div>
          `;
          tile.onclick = () => {
            if (item.is_dir) loadDir(item.path);
            else previewItem(item);
          };
          el.appendChild(tile);
          continue;
        }
        const row = document.createElement('div');
        row.className = 'row' + (selectedPath === item.path ? ' active' : '');
        const icon = item.is_dir
          ? '<svg width="18" height="18" viewBox="0 0 24 24" fill="#E6F7F5" stroke="#0F9D92" stroke-width="2"><path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z"/></svg>'
          : '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#5C727C" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>';
        const sizeLabel = `${fmtBytes(item.raw_bytes)} → ${fmtBytes(item.compressed_bytes)}`;
        const pctLabel = `-%${item.saved_pct}`;
        row.innerHTML = `
          <div>${icon}</div>
          <div class="row-name" title="${item.name}">${item.name}</div>
          <div class="row-meta">${sizeLabel}</div>
          <div class="row-meta" style="color:var(--accent);font-weight:600;">${pctLabel}</div>
          <div class="row-actions">
            <button onclick="event.stopPropagation(); extractPath('${item.path.replace(/'/g, "\\'")}')">Çıkar</button>
            <button class="danger" onclick="event.stopPropagation(); deletePath('${item.path.replace(/'/g, "\\'")}')">Sil</button>
          </div>
        `;
        row.onclick = () => {
          if (item.is_dir) loadDir(item.path);
          else previewItem(item);
        };
        el.appendChild(row);
      }
    }

    async function previewItem(item) {
      selectedPath = item.path;
      loadDir(cwd);
      document.getElementById('previewTitle').textContent = item.name;
      document.getElementById('previewActions').innerHTML =
        `<button onclick="extractPath('${item.path.replace(/'/g, "\\'")}')">Dışarı Çıkar</button>`;
      const body = document.getElementById('previewBody');
      const url = '/api/raw?path=' + encodeURIComponent(item.path);
      const ext = item.name.split('.').pop().toLowerCase();

      if (['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg'].includes(ext)) {
        body.innerHTML = `<img src="${url}" alt="${item.name}" />`;
      } else if (ext === 'pdf') {
        body.innerHTML = `<iframe src="${url}"></iframe>`;
      } else if (['txt', 'md', 'json', 'csv', 'py', 'js', 'ts', 'html', 'css', 'php', 'sx', 'c', 'h', 'java', 'yaml', 'yml', 'xml', 'log', 'sh'].includes(ext) || (item.mime && item.mime.startsWith('text/'))) {
        const resp = await fetch(url);
        const txt = await resp.text();
        const pre = document.createElement('pre');
        pre.textContent = txt.slice(0, 120000);
        body.innerHTML = '';
        body.appendChild(pre);
      } else {
        body.innerHTML = `<div class="empty"><strong>${item.name}</strong><br/>Boyut: ${fmtBytes(item.raw_bytes)} (Sıkışmış: ${fmtBytes(item.compressed_bytes)})<br/><br/>Bu dosya türünü açmak için "Dışarı Çıkar" düğmesini kullanabilirsiniz.</div>`;
      }
    }

    async function uploadFileList(filePairs) {
      if (!filePairs.length) return;
      const fd = new FormData();
      fd.append('target_dir', cwd);
      for (const pair of filePairs) {
        fd.append('file', pair.file, pair.relPath);
      }
      const res = await fetch('/api/upload', { method: 'POST', body: fd });
      const data = await res.json();
      showToast(`${data.added} öğe sıkıştırılarak kasaya eklendi`);
      await loadDir(cwd);
    }

    document.getElementById('filePicker').onchange = (e) => {
      const pairs = Array.from(e.target.files).map(f => ({ file: f, relPath: f.name }));
      uploadFileList(pairs);
      e.target.value = '';
    };

    document.getElementById('folderPicker').onchange = (e) => {
      const pairs = Array.from(e.target.files).map(f => ({ file: f, relPath: f.webkitRelativePath || f.name }));
      uploadFileList(pairs);
      e.target.value = '';
    };

    async function traverseEntry(entry, prefix = '') {
      if (entry.isFile) {
        return new Promise(resolve => {
          entry.file(f => resolve([{ file: f, relPath: prefix + f.name }]));
        });
      }
      if (entry.isDirectory) {
        const reader = entry.createReader();
        const entries = await new Promise(resolve => reader.readEntries(resolve));
        let all = [];
        for (const child of entries) {
          all = all.concat(await traverseEntry(child, prefix + entry.name + '/'));
        }
        return all;
      }
      return [];
    }

    const dz = document.getElementById('dropZone');
    dz.ondragover = (e) => { e.preventDefault(); dz.classList.add('dragover'); };
    dz.ondragleave = () => dz.classList.remove('dragover');
    dz.ondrop = async (e) => {
      e.preventDefault();
      dz.classList.remove('dragover');
      const items = Array.from(e.dataTransfer.items || []);
      let pairs = [];
      for (const it of items) {
        const entry = it.webkitGetAsEntry ? it.webkitGetAsEntry() : null;
        if (entry) pairs = pairs.concat(await traverseEntry(entry));
      }
      if (!pairs.length && e.dataTransfer.files) {
        pairs = Array.from(e.dataTransfer.files).map(f => ({ file: f, relPath: f.name }));
      }
      uploadFileList(pairs);
    };

    async function extractPath(path) {
      const res = await fetch('/api/extract', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path })
      });
      const data = await res.json();
      showToast(`${data.extracted} dosya çıkarıldı: ${data.dest_dir}`);
    }

    async function deletePath(path) {
      const res = await fetch('/api/delete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path })
      });
      await res.json();
      if (selectedPath === path) {
        selectedPath = '';
        document.getElementById('previewBody').innerHTML = '<div class="empty">Öğe silindi.</div>';
      }
      showToast('Kasa güncellendi');
      await loadDir(cwd);
    }

    loadDir('');
  </script>
</body>
</html>
"""


def _parse_multipart(content_type: str, body: bytes) -> Tuple[str, List[Tuple[str, bytes]]]:
    """Parse multipart/form-data without deprecated cgi module (Python 3.13+ safe)."""
    import email.parser
    raw_msg = (f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n").encode("utf-8") + body
    msg = email.parser.BytesParser().parsebytes(raw_msg)
    target_dir = ""
    entries: List[Tuple[str, bytes]] = []
    for part in msg.walk():
        disp = part.get("Content-Disposition", "")
        if not disp or "form-data" not in disp:
            continue
        name = part.get_param("name", header="content-disposition")
        filename = part.get_filename()
        payload = part.get_payload(decode=True) or b""
        if name == "target_dir":
            target_dir = payload.decode("utf-8", errors="replace").strip()
        elif filename:
            entries.append((filename, payload))
    return target_dir, entries


def make_handler(vault: SMZVaultArchive):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, obj: Dict[str, Any]) -> None:
            raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            if parsed.path == "/":
                raw = _UI_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            if parsed.path == "/api/list":
                sub = qs.get("path", [""])[0]
                self._send_json(200, vault.list_dir(sub))
                return
            if parsed.path == "/api/raw":
                sub = qs.get("path", [""])[0]
                try:
                    data, mime = vault.read_file_bytes(sub)
                    self.send_response(200)
                    self.send_header("Content-Type", mime)
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                except FileNotFoundError:
                    self._send_json(404, {"error": "Not found"})
                return
            self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)
            if self.path == "/api/upload":
                ctype = self.headers.get("Content-Type", "")
                target_dir, entries = _parse_multipart(ctype, body)
                res = vault.add_bytes(entries, target_dir=target_dir)
                self._send_json(200, res)
                return
            if self.path == "/api/add-paths":
                data = json.loads(body.decode("utf-8") or "{}")
                paths = [Path(p) for p in (data.get("paths") or []) if str(p).strip()]
                res = vault.add_local_paths(paths, target_dir=str(data.get("target_dir", "")))
                self._send_json(200, res)
                return
            if self.path == "/api/extract":
                data = json.loads(body.decode("utf-8") or "{}")
                res = vault.extract(data.get("path", ""), data.get("dest_dir") or DEFAULT_EXTRACT_DIR)
                self._send_json(200, res)
                return
            if self.path == "/api/delete":
                data = json.loads(body.decode("utf-8") or "{}")
                res = vault.delete(data.get("path", ""))
                self._send_json(200, res)
                return
            self._send_json(404, {"error": "Not found"})

    return Handler


def _find_free_port(preferred: int = 8765) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def main() -> int:
    parser = argparse.ArgumentParser(description="SynaxMagicZIP Desktop Folder Vault")
    parser.add_argument("--archive", default=str(DEFAULT_ARCHIVE))
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("add_paths", nargs="*", help="Optional files/folders to compress on launch")
    args = parser.parse_args()

    vault = SMZVaultArchive(args.archive)
    if args.add_paths:
        vault.add_local_paths([Path(p) for p in args.add_paths])

    port = _find_free_port(args.port)
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(vault))
    url = f"http://127.0.0.1:{port}/"
    print(f"Synax SMZ App running at {url} (archive: {vault.archive_path})")
    if not args.no_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
