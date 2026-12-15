"""
SYNAX Rust-Surpassing Self-Diagnostic Compiler Engine (`src/synax/diagnostics.py`)
===================================================================================
Collects multiple lexical, syntactic, type, numerical-safety, and formal-invariant
diagnostics in a single pass, renders rustc-style caret-annotated source snippets
with `help:` / `note:` / `fix:` hints, and emits machine-applicable Quick Fixes
for both the SYNAX LSP server (`src/synax/lsp/server.py`) and VS Code / Web IDE.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import difflib
import json
import re
from typing import Any, Dict, List, Optional

from synax.lexer import KEYWORDS, SynaxLexError, tokenize
from synax.parser import SynaxParseError, parse_module
from synax.type_system import SynaxTypeError

BUILTIN_SYMBOLS = sorted(
    set(KEYWORDS)
    | {
        "sum",
        "mean",
        "l2_norm",
        "norm",
        "dot",
        "window_mean",
        "clamp",
        "relu",
        "sigmoid",
        "tanh",
        "sqrt",
        "abs",
        "exp",
        "log",
        "max",
        "min",
        "heal",
        "reject",
        "zero_output",
        "neon",
        "avx2",
        "llvm",
        "f32",
        "f64",
        "i32",
        "i64",
        "bool",
        "tensor",
    }
)


@dataclass
class QuickFix:
    title: str
    line: int
    col: int
    end_line: int
    end_col: int
    replacement: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SynaxDiagnostic:
    code: str
    severity: str  # "error" | "warning" | "hint"
    message: str
    line: int
    col: int
    end_line: int
    end_col: int
    label: str = ""
    help: str = ""
    note: str = ""
    fixes: List[QuickFix] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["fixes"] = [f.to_dict() for f in self.fixes]
        return d


def _line_col_from_offset(source: str, offset: int) -> tuple[int, int]:
    offset = max(0, min(len(source), offset))
    before = source[:offset]
    line = before.count("\n") + 1
    last_nl = before.rfind("\n")
    col = offset + 1 if last_nl == -1 else offset - last_nl
    return line, col


def _extract_declared_symbols(source: str) -> set[str]:
    syms: set[str] = set()
    for m in re.finditer(r"\b(?:kernel|fn|let)\s+([A-Za-z_][A-Za-z0-9_]*)", source):
        syms.add(m.group(1))
    for m in re.finditer(r"\bkernel\s+[A-Za-z_][A-Za-z0-9_]*\s*\(([^)]*)\)", source):
        for param in m.group(1).split(","):
            pm = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*:", param)
            if pm:
                syms.add(pm.group(1))
    return syms


def _check_balanced_delimiters(source: str) -> List[SynaxDiagnostic]:
    pairs = {"(": ")", "{": "}", "[": "]"}
    closing = {v: k for k, v in pairs.items()}
    stack: List[tuple[str, int, int]] = []
    diags: List[SynaxDiagnostic] = []
    in_str = False
    escape = False
    in_line_comment = False

    line = 1
    col = 0
    for ch in source:
        if ch == "\n":
            line += 1
            col = 0
            in_line_comment = False
            continue
        col += 1
        if in_line_comment:
            continue
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
            continue
        if ch == "#":
            in_line_comment = True
            continue
        if ch in pairs:
            stack.append((ch, line, col))
        elif ch in closing:
            expected_open = closing[ch]
            if not stack:
                diags.append(
                    SynaxDiagnostic(
                        code="E0102",
                        severity="error",
                        message=f"Eşleşmeyen kapatma ayracı `{ch}`",
                        line=line,
                        col=col,
                        end_line=line,
                        end_col=col + 1,
                        label=f"beklenmeyen `{ch}`",
                        help=f"Fazla `{ch}` karakterini kaldırın veya öncesine `{expected_open}` ekleyin.",
                        fixes=[QuickFix(f"Fazla `{ch}` karakterini kaldır", line, col, line, col + 1, "")],
                    )
                )
            elif stack[-1][0] != expected_open:
                op, oline, ocol = stack.pop()
                diags.append(
                    SynaxDiagnostic(
                        code="E0103",
                        severity="error",
                        message=f"Ayraç uyumsuzluğu: `{op}` için `{pairs[op]}` bekleniyordu, `{ch}` bulundu",
                        line=line,
                        col=col,
                        end_line=line,
                        end_col=col + 1,
                        label=f"satır {oline}:{ocol} içindeki `{op}` ile eşleşmiyor",
                        help=f"`{ch}` yerine `{pairs[op]}` kullanın.",
                        fixes=[QuickFix(f"`{ch}` -> `{pairs[op]}` düzelt", line, col, line, col + 1, pairs[op])],
                    )
                )
            else:
                stack.pop()

    for op, oline, ocol in stack:
        diags.append(
            SynaxDiagnostic(
                code="E0104",
                severity="error",
                message=f"Kapatılmamış ayraç `{op}`",
                line=oline,
                col=ocol,
                end_line=oline,
                end_col=ocol + 1,
                label=f"bu `{op}` kapatılmadı",
                help=f"Bloğun sonuna `{pairs[op]}` ekleyin.",
            )
        )
    return diags


def _static_self_analysis(source: str, strict: bool = False) -> List[SynaxDiagnostic]:
    diags: List[SynaxDiagnostic] = []
    lines = source.splitlines()
    declared = _extract_declared_symbols(source)
    known = set(BUILTIN_SYMBOLS) | declared

    # 1. Division by zero check (E0312)
    for idx, ln in enumerate(lines, start=1):
        code_part = ln.split("//", 1)[0].split("#", 1)[0]
        m = re.search(r"/\s*(0+(?:\.0+)?)\b", code_part)
        if m:
            c1 = m.start(1) + 1
            c2 = m.end(1) + 1
            diags.append(
                SynaxDiagnostic(
                    code="E0312",
                    severity="error",
                    message="Sıfıra bölme hatası (IEEE-754 Inf/NaN riski)",
                    line=idx,
                    col=c1,
                    end_line=idx,
                    end_col=c2,
                    label="sıfır bölen tespit edildi",
                    help="Böleni pozitif bir eşikle koruyun (ör. `max(denom, 1e-6)` veya `clamp(...)`).",
                    note="SYNAX 0-ULP güvenlik kuralı deterministik olmayan Inf/NaN üretimini engeller.",
                    fixes=[QuickFix("Böleni `1e-6` ile değiştir", idx, c1, idx, c2, "1e-6")],
                )
            )

    # 2. Missing safety block in kernel (W0002 - strict/audit mode)
    has_kernel = re.search(r"\bkernel\s+([A-Za-z_][A-Za-z0-9_]*)", source)
    if strict and has_kernel and not re.search(r"\bsafety\s*\{", source):
        k_line, k_col = _line_col_from_offset(source, has_kernel.start())
        brace_m = re.search(r"\{", source[has_kernel.start() :])
        fix_list: List[QuickFix] = []
        if brace_m:
            b_off = has_kernel.start() + brace_m.end()
            bl, bc = _line_col_from_offset(source, b_off)
            fix_list.append(
                QuickFix(
                    "Ranvier `safety { nonfinite = heal(0.0); }` bloğu ekle",
                    bl,
                    bc,
                    bl,
                    bc,
                    "\n  safety { nonfinite = heal(0.0); }",
                )
            )
        diags.append(
            SynaxDiagnostic(
                code="W0002",
                severity="warning",
                message=f"`{has_kernel.group(1)}` çekirdeğinde Ranvier `safety` immün kalkanı tanımlı değil",
                line=k_line,
                col=k_col,
                end_line=k_line,
                end_col=k_col + len("kernel"),
                label="`safety { nonfinite = heal(0.0); }` eksik",
                help="Sensör NaN/Inf bozulmalarına karşı `safety { nonfinite = heal(0.0); }` veya `reject` ekleyin.",
                note="Rust'ta bulunmayan biyomedikal Ranvier İmmün Kalkanı çalışma zamanı kararlılığını garanti eder.",
                fixes=fix_list,
            )
        )

    # 3. Missing formal invariant warning (W0003 - strict/audit mode)
    if strict and has_kernel and not re.search(r"\binvariant\b", source):
        k_line, k_col = _line_col_from_offset(source, has_kernel.start())
        diags.append(
            SynaxDiagnostic(
                code="W0003",
                severity="hint",
                message=f"`{has_kernel.group(1)}` çekirdeği için formal `invariant` sınır kanıtı eklenebilir",
                line=k_line,
                col=k_col,
                end_line=k_line,
                end_col=k_col + len("kernel"),
                label="formal aralık kanıtı yok",
                help="0-ULP taşma kanıtı için `invariant` ifadesi ekleyin.",
            )
        )

    # 4. Unused `let` bindings (W0001)
    for m in re.finditer(r"\blet\s+([A-Za-z_][A-Za-z0-9_]*)\b", source):
        var_name = m.group(1)
        if var_name.startswith("_"):
            continue
        occurrences = len(re.findall(rf"\b{re.escape(var_name)}\b", source))
        if occurrences <= 1:
            vl, vc = _line_col_from_offset(source, m.start(1))
            diags.append(
                SynaxDiagnostic(
                    code="W0001",
                    severity="warning",
                    message=f"Kullanılmayan değişken: `{var_name}`",
                    line=vl,
                    col=vc,
                    end_line=vl,
                    end_col=vc + len(var_name),
                    label="tanımlandı ama hiç okunmadı",
                    help=f"Kasıtlı ise adını `_{var_name}` yapın veya satırı kaldırın.",
                    fixes=[QuickFix(f"`_{var_name}` olarak işaretle", vl, vc, vl, vc + len(var_name), f"_{var_name}")],
                )
            )

    # 5. Potential unknown call / typo check with Levenshtein suggestion (E0201)
    for idx, ln in enumerate(lines, start=1):
        code_part = ln.split("//", 1)[0].split("#", 1)[0]
        for cm in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(", code_part):
            fn_name = cm.group(1)
            if fn_name in known:
                continue
            # Ignore declaration headers like `kernel foo(`
            prefix = code_part[: cm.start()].rstrip()
            if prefix.endswith(("kernel", "fn")):
                continue
            close = difflib.get_close_matches(fn_name, sorted(known), n=1, cutoff=0.6)
            c1 = cm.start(1) + 1
            c2 = cm.end(1) + 1
            fixes = [QuickFix(f"`{close[0]}` ile değiştir", idx, c1, idx, c2, close[0])] if close else []
            help_msg = f"Bunu mu demek istediniz: `{close[0]}`?" if close else f"`{fn_name}` fonksiyonunu tanımlayın."
            diags.append(
                SynaxDiagnostic(
                    code="E0201",
                    severity="error",
                    message=f"Tanımsız fonksiyon çağrısı: `{fn_name}`",
                    line=idx,
                    col=c1,
                    end_line=idx,
                    end_col=c2,
                    label="kapsamda bulunamadı",
                    help=help_msg,
                    fixes=fixes,
                )
            )
    return diags


def analyze_sx(source: str, filename: str = "main.sx", strict: bool = False) -> List[SynaxDiagnostic]:
    """Run Lexer, Parser, TypeChecker, and SYNAX Self-Analysis, returning sorted diagnostics."""
    diags: List[SynaxDiagnostic] = []
    if not source.strip():
        return [
            SynaxDiagnostic(
                code="W0000",
                severity="hint",
                message="Boş `.sx` dosyası",
                line=1,
                col=1,
                end_line=1,
                end_col=1,
                help="Başlamak için bir `kernel` tanımı ekleyin.",
            )
        ]

    # Step 1: Delimiter balance check (collects all unmatched brackets/braces at once)
    diags.extend(_check_balanced_delimiters(source))

    # Step 2: Deterministic Lexer
    def _exc_span(err: Exception) -> tuple[int, int, int, int]:
        sp = getattr(err, "span", None)
        if sp is not None:
            return (
                max(1, int(getattr(sp, "line", 1) or 1)),
                max(1, int(getattr(sp, "col", 1) or 1)),
                max(1, int(getattr(sp, "end_line", getattr(sp, "line", 1)) or 1)),
                max(2, int(getattr(sp, "end_col", getattr(sp, "col", 1) + 1) or 2)),
            )
        ln = max(1, int(getattr(err, "line", 1) or 1))
        col = max(1, int(getattr(err, "column", getattr(err, "col", 1)) or 1))
        return ln, col, ln, col + 1

    lex_ok = True
    try:
        tokenize(source)
    except SynaxLexError as exc:
        lex_ok = False
        ln, col, eln, ecol = _exc_span(exc)
        diags.append(
            SynaxDiagnostic(
                code="E0001",
                severity="error",
                message=getattr(exc, "message", str(exc)),
                line=ln,
                col=col,
                end_line=eln,
                end_col=ecol,
                label="geçersiz sözcük birimi (token)",
                help="Geçersiz karakteri veya kapatılmamış dize sabitini düzeltin.",
            )
        )

    # Step 3: Parser & TypeChecker
    if lex_ok:
        try:
            parse_module(source, check_types=True)
        except SynaxParseError as exc:
            ln, col, eln, ecol = _exc_span(exc)
            diags.append(
                SynaxDiagnostic(
                    code="E0101",
                    severity="error",
                    message=getattr(exc, "message", str(exc)),
                    line=ln,
                    col=col,
                    end_line=eln,
                    end_col=ecol,
                    label="sözdizimi hatası",
                    help="İfade sonundaki `;` işaretini veya blok yapısını kontrol edin.",
                )
            )
        except SynaxTypeError as exc:
            ln, col, eln, ecol = _exc_span(exc)
            diags.append(
                SynaxDiagnostic(
                    code="E0308",
                    severity="error",
                    message=getattr(exc, "message", str(exc)),
                    line=ln,
                    col=col,
                    end_line=eln,
                    end_col=ecol,
                    label="tip uyuşmazlığı",
                    help="Beklenen tensör veya skaler tipiyle uyumlu ifade kullanın.",
                )
            )

    # Step 4: Semantic, numerical & safety self-analysis
    diags.extend(_static_self_analysis(source, strict=strict))

    # Deduplicate by (code, line, col)
    seen: set[tuple[str, int, int]] = set()
    unique: List[SynaxDiagnostic] = []
    for d in sorted(diags, key=lambda x: (0 if x.severity == "error" else 1, x.line, x.col)):
        key = (d.code, d.line, d.col)
        if key not in seen:
            seen.add(key)
            unique.append(d)
    return unique


def render_rustc_style(source: str, diagnostics: List[SynaxDiagnostic], filename: str = "main.sx") -> str:
    """Render diagnostics in rich Rust-surpassing caret format with help/note/fix lines."""
    if not diagnostics:
        return f"✓ {filename}: 0 hata, 0 uyarı (SYNAX 0-ULP doğrulaması temiz)"

    lines = source.splitlines()
    blocks: List[str] = []
    for d in diagnostics:
        src_line = lines[d.line - 1] if 1 <= d.line <= len(lines) else ""
        gutter = str(d.line)
        pad = " " * len(gutter)
        caret_len = max(1, d.end_col - d.col)
        carets = (" " * max(0, d.col - 1)) + ("^" * caret_len)
        if d.label:
            carets += f" {d.label}"
        parts = [
            f"{d.severity}[{d.code}]: {d.message}",
            f" {pad}--> {filename}:{d.line}:{d.col}",
            f" {pad} |",
            f" {gutter} | {src_line}",
            f" {pad} | {carets}",
        ]
        if d.help:
            parts.append(f" {pad} = help: {d.help}")
        if d.note:
            parts.append(f" {pad} = note: {d.note}")
        if d.fixes:
            parts.append(f" {pad} = fix: {d.fixes[0].title}")
        blocks.append("\n".join(parts))

    err_n = sum(1 for d in diagnostics if d.severity == "error")
    warn_n = sum(1 for d in diagnostics if d.severity == "warning")
    blocks.append(f"\nÖzet: {err_n} hata, {warn_n} uyarı ({filename})")
    return "\n\n".join(blocks)


def analyze_sx_json(source: str, filename: str = "main.sx", strict: bool = True) -> str:
    """CLI/Web/Extension helper returning JSON diagnostics + rustc-style report."""
    diags = analyze_sx(source, filename=filename, strict=strict)
    return json.dumps(
        {
            "ok": not any(d.severity == "error" for d in diags),
            "filename": filename,
            "diagnostics": [d.to_dict() for d in diags],
            "report": render_rustc_style(source, diags, filename=filename),
        },
        ensure_ascii=False,
    )
