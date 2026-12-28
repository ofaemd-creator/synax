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
import sys
from pathlib import Path
from typing import List, Sequence

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from synax.interpreter import ReferenceInterpreter
from synax_ir import parse_sx


def _parse_float_csv(raw: str) -> List[float]:
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if not parts:
        raise ValueError("Empty numeric channel input.")
    return [float(p) for p in parts]


def cmd_check(path: Path) -> int:
    src = path.read_text(encoding="utf-8")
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


def cmd_run(path: Path, a_vals: Sequence[float], b_vals: Sequence[float] | None, strict: bool) -> int:
    src = path.read_text(encoding="utf-8")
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
        "language": "SYNAX 1.0 (.sx)",
        "keywords": ["synax", "kernel", "intent", "require", "safety", "let", "return", "optimize", "target"],
        "types": ["tensor<f32>", "f32", "q16_16"],
        "safety_policies": ["nonfinite = heal(val)", "nonfinite = reject", "range_check = clamp(min, max)"],
        "builtins": ["relu", "sigmoid", "tanh", "fma", "select", "clamp", "shape", "sum", "mean", "min", "max", "abs", "sqrt", "exp", "log"],
        "targets": ["auto", "neon", "avx2", "llvm", "c", "reference_interpreter_f32"],
    }
    print(json.dumps(catalog, ensure_ascii=False, indent=2))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="synax", description="SYNAX (.sx) Language CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="Validate and inspect a .sx kernel")
    p_check.add_argument("file", type=Path)

    p_run = sub.add_parser("run", help="Execute a .sx kernel with CSV float inputs")
    p_run.add_argument("file", type=Path)
    p_run.add_argument("--a", required=True, help="Comma-separated floats for channel A")
    p_run.add_argument("--b", default=None, help="Comma-separated floats for channel B")
    p_run.add_argument("--strict", action="store_true", help="Raise on NaN/Inf when nonfinite=reject")

    sub.add_parser("list-ops", help="List SYNAX 1.0 keywords, safety rules, and builtins")

    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("run", "check"):
        from synax.program import komut
        if (rc := komut(argv[0], argv[1:])) is not None:
            return rc
    args = parser.parse_args(argv)
    if args.command == "check":
        return cmd_check(args.file)
    if args.command == "run":
        a_vals = _parse_float_csv(args.a)
        b_vals = _parse_float_csv(args.b) if args.b is not None else None
        return cmd_run(args.file, a_vals, b_vals, args.strict)
    if args.command == "list-ops":
        return cmd_list_ops()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
