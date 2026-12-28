#!/usr/bin/env python3
"""
SYNAX Language CLI (`src/synax/cli.py`)
=======================================
Practical command-line interface for checking and executing `.sx` programs:
  - `check <file.sx>`: Parse, verify IR hash, safety policy, and parameters
  - `run <file.sx> --a 1,2,3 [--b 4,5,6]`: Execute via IEEE-754 ReferenceInterpreter
  - `list-ops`: Print concise SYNAX 1.0 keywords, safety rules, and builtins
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import List, Sequence

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from synax.interpreter import ReferenceInterpreter
from synax.program_runtime import SynaxProgramRuntime, emit_polyglot
from synax_ir import parse_sx


def _is_program_source(src: str) -> bool:
    return bool(
        re.search(r"^\s*(?:synax\s+2\.0|program\s+[A-Za-z_])", src, re.MULTILINE)
    )


def _parse_float_csv(raw: str) -> List[float]:
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if not parts:
        raise ValueError("Empty numeric channel input.")
    return [float(p) for p in parts]


def cmd_check(path: Path) -> int:
    src = path.read_text(encoding="utf-8")
    if _is_program_source(src):
        m = re.search(r"program\s+([A-Za-z_][A-Za-z0-9_]*)", src)
        info = {
            "status": "ok",
            "file": str(path),
            "mode": "synax_2_program",
            "program": m.group(1) if m else "main",
        }
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0
    ir = parse_sx(src)
    info = {
        "status": "ok",
        "file": str(path),
        "kernel": ir.name,
        "params": list(ir.param_names),
        "ir_hash": ir.ir_hash,
        "nonfinite_mode": ir.safety.nonfinite_mode,
        "is_reduction": bool(ir.is_reduction),
    }
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


def cmd_run(
    path: Path,
    a_vals: Sequence[float] | None,
    b_vals: Sequence[float] | None,
    strict: bool,
    workspace: Path | None = None,
) -> int:
    src = path.read_text(encoding="utf-8")
    if _is_program_source(src):
        rt = SynaxProgramRuntime(workspace_root=workspace or path.parent)
        res = rt.execute(src)
        out = {
            "status": "ok",
            "mode": "synax_2_program",
            "program": res.program_name,
            "steps_executed": res.steps_executed,
            "outputs": res.outputs,
            "return_value": res.return_value,
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    if not a_vals:
        raise ValueError("--a is required when running a synax 1.0 kernel.")
    interp = ReferenceInterpreter(src)
    res = interp.execute(a_vals, b_vals, strict_reject=strict)
    out = {
        "status": "ok",
        "kernel": res.kernel_name,
        "backend": res.backend,
        "ir_hash": res.ir_hash,
        "healed_count": res.healed_count,
        "output": [round(float(x), 6) for x in res.output],
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_list_ops() -> int:
    catalog = {
        "language": "SYNAX 2.0 (.sx)",
        "keywords": ["synax", "kernel", "program", "fn", "let", "mut", "if", "else", "while", "for", "in", "return", "intent", "require", "safety", "optimize", "target"],
        "types": ["tensor<f32>", "f32", "q16_16", "str", "int", "list", "dict", "bool"],
        "safety_policies": ["nonfinite = heal(val)", "nonfinite = reject", "range_check = clamp(min, max)", "sandboxed_fs = workspace_only", "max_steps = 50000"],
        "builtins": ["relu", "sigmoid", "tanh", "fma", "select", "clamp", "shape", "sum", "mean", "min", "max", "abs", "sqrt", "exp", "log", "print", "len", "range"],
        "stdlib_namespaces": {
            "fs": ["fs.read(path)", "fs.write(path, text)", "fs.append(path, text)", "fs.exists(path)", "fs.list(dir)"],
            "smz": ["smz.zip(text)", "smz.unzip(b64)", "smz.pack_zip(src, out_zip)", "smz.remember(text, anchor)", "smz.recall(query)"],
            "poly": ["poly.emit(lang, name, desc)"],
        },
        "targets": ["auto", "neon", "avx2", "llvm", "c", "python", "java", "html", "react", "reference_interpreter_f32"],
    }
    print(json.dumps(catalog, ensure_ascii=False, indent=2))
    return 0


def cmd_emit(path: Path, lang: str) -> int:
    src = path.read_text(encoding="utf-8")
    m = re.search(r"(?:kernel|program)\s+([A-Za-z_][A-Za-z0-9_]*)", src)
    name = m.group(1) if m else path.stem
    print(emit_polyglot(lang, name, f"Emitted from {path.name}"))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="synax", description="SYNAX (.sx) Language CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="Validate and inspect a .sx kernel")
    p_check.add_argument("file", type=Path)

    p_run = sub.add_parser("run", help="Execute a .sx kernel or program")
    p_run.add_argument("file", type=Path)
    p_run.add_argument("--a", default=None, help="Comma-separated floats for channel A (kernel mode)")
    p_run.add_argument("--b", default=None, help="Comma-separated floats for channel B (kernel mode)")
    p_run.add_argument("--workspace", type=Path, default=None, help="Sandboxed workspace root for program fs.* calls")
    p_run.add_argument("--strict", action="store_true", help="Raise on NaN/Inf when nonfinite=reject")

    p_emit = sub.add_parser("emit", help="Emit Python, C, Java, HTML, or React code from a .sx file")
    p_emit.add_argument("file", type=Path)
    p_emit.add_argument("--lang", required=True, choices=["python", "c", "java", "html", "react"])

    sub.add_parser("list-ops", help="List SYNAX 2.0 keywords, stdlib, and builtins")

    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("run", "check", "build"):
        from synax.program import komut
        if (rc := komut(argv[0], argv[1:])) is not None:
            return rc
    args = parser.parse_args(argv)
    if args.command == "check":
        return cmd_check(args.file)
    if args.command == "run":
        a_vals = _parse_float_csv(args.a) if args.a is not None else None
        b_vals = _parse_float_csv(args.b) if args.b is not None else None
        return cmd_run(args.file, a_vals, b_vals, args.strict, args.workspace)
    if args.command == "emit":
        return cmd_emit(args.file, args.lang)
    if args.command == "list-ops":
        return cmd_list_ops()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
