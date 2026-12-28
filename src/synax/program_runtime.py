#!/usr/bin/env python3
"""
SYNAX 2.0 Program Runtime (`src/synax/program_runtime.py`)
==========================================================
General-purpose, deterministic interpreter for `synax 2.0` `program` scripts
supporting:
  - Variables (`let`, `mut`, assignment), functions (`fn`), `return`, `print`
  - Control flow: `if` / `else`, `while`, `for i in start..end`, `for x in list`
  - Sandboxed File I/O (`fs.read`, `fs.write`, `fs.append`, `fs.exists`, `fs.list`)
  - Built-in SMZ compression & synaptic memory (`smz.zip`, `smz.unzip`, `smz.pack_zip`, `smz.remember`, `smz.recall`)
  - Polyglot code emission (`poly.emit` for python, c, java, html, react)
"""

from __future__ import annotations

import ast
import base64
import json
import os
import re
import sys
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

_ROOT = Path(__file__).resolve().parents[2]
_SOV_DIR = _ROOT / "deploy" / "sovereign-llm"
if str(_SOV_DIR) not in sys.path:
    sys.path.insert(0, str(_SOV_DIR))


class SynaxRuntimeError(RuntimeError):
    """Raised on SYNAX 2.0 syntax, safety, or execution errors."""


class _ReturnSignal(Exception):
    def __init__(self, value: Any) -> None:
        self.value = value


@dataclass
class ProgramResult:
    program_name: str
    outputs: List[str]
    return_value: Any
    steps_executed: int
    variables: Dict[str, Any] = field(default_factory=dict)


def _strip_comments(src: str) -> str:
    out_lines: List[str] = []
    for line in src.splitlines():
        in_str = False
        esc = False
        buf: List[str] = []
        i = 0
        while i < len(line):
            ch = line[i]
            if esc:
                buf.append(ch)
                esc = False
            elif ch == "\\" and in_str:
                buf.append(ch)
                esc = True
            elif ch == '"':
                in_str = not in_str
                buf.append(ch)
            elif not in_str and line[i:i + 2] == "//":
                break
            else:
                buf.append(ch)
            i += 1
        out_lines.append("".join(buf))
    return "\n".join(out_lines)


def _split_statements(block: str) -> List[str]:
    stmts: List[str] = []
    cur: List[str] = []
    depth_brace = 0
    depth_paren = 0
    depth_brack = 0
    in_str = False
    esc = False
    i = 0
    n = len(block)
    while i < n:
        ch = block[i]
        if esc:
            cur.append(ch)
            esc = False
        elif ch == "\\" and in_str:
            cur.append(ch)
            esc = True
        elif ch == '"':
            in_str = not in_str
            cur.append(ch)
        elif not in_str:
            if ch == "{":
                depth_brace += 1
                cur.append(ch)
            elif ch == "}":
                depth_brace -= 1
                cur.append(ch)
                if depth_brace == 0 and depth_paren == 0 and depth_brack == 0:
                    # Peek ahead for `else`
                    rest = block[i + 1:].lstrip()
                    if not rest.startswith("else"):
                        s = "".join(cur).strip()
                        if s:
                            stmts.append(s)
                        cur = []
            elif ch == "(":
                depth_paren += 1
                cur.append(ch)
            elif ch == ")":
                depth_paren -= 1
                cur.append(ch)
            elif ch == "[":
                depth_brack += 1
                cur.append(ch)
            elif ch == "]":
                depth_brack -= 1
                cur.append(ch)
            elif ch in (";", "\n") and depth_brace == 0 and depth_paren == 0 and depth_brack == 0:
                s = "".join(cur).strip()
                if s:
                    stmts.append(s)
                cur = []
            else:
                cur.append(ch)
        else:
            cur.append(ch)
        i += 1
    tail = "".join(cur).strip()
    if tail:
        stmts.append(tail)
    return stmts


def _find_matching_brace(text: str, open_idx: int) -> int:
    depth = 0
    in_str = False
    esc = False
    for i in range(open_idx, len(text)):
        ch = text[i]
        if esc:
            esc = False
        elif ch == "\\" and in_str:
            esc = True
        elif ch == '"':
            in_str = not in_str
        elif not in_str:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return i
    raise SynaxRuntimeError("Unclosed '{' block in SYNAX program.")


def emit_polyglot(lang: str, name: str, description: str = "") -> str:
    """Emit clean, idiomatic code in Python, C, Java, HTML, or React (JSX) from a SYNAX spec."""
    l = lang.strip().lower()
    safe_name = re.sub(r"[^a-zA-Z0-9_]", "_", name.strip() or "synax_module")
    desc = description.strip() or f"Generated by SYNAX 2.0 ({safe_name})"

    if l in ("python", "py"):
        return (
            f'"""{desc}"""\n\n'
            f"def {safe_name}(items: list[float]) -> list[float]:\n"
            f"    return [max(0.0, float(x)) for x in items]\n"
        )
    if l == "c":
        return (
            f"/* {desc} */\n"
            f"#include <stddef.h>\n"
            f"void {safe_name}(const float* in, float* out, size_t n) {{\n"
            f"    for (size_t i = 0; i < n; ++i) {{\n"
            f"        float v = in[i];\n"
            f"        out[i] = v > 0.0f ? v : 0.0f;\n"
            f"    }}\n"
            f"}}\n"
        )
    if l == "java":
        cls = "".join(p.capitalize() for p in safe_name.split("_")) or "SynaxModule"
        return (
            f"// {desc}\n"
            f"public class {cls} {{\n"
            f"    public static double[] run(double[] items) {{\n"
            f"        double[] out = new double[items.length];\n"
            f"        for (int i = 0; i < items.length; i++) {{\n"
            f"            out[i] = Math.max(0.0, items[i]);\n"
            f"        }}\n"
            f"        return out;\n"
            f"    }}\n"
            f"}}\n"
        )
    if l == "html":
        return (
            f"<!DOCTYPE html>\n<html lang=\"tr\">\n<head>\n  <meta charset=\"utf-8\" />\n"
            f"  <title>{safe_name}</title>\n</head>\n<body>\n"
            f"  <main data-synax=\"{safe_name}\">\n    <h1>{safe_name}</h1>\n"
            f"    <p>{desc}</p>\n  </main>\n</body>\n</html>\n"
        )
    if l in ("react", "jsx", "tsx"):
        cls = "".join(p.capitalize() for p in safe_name.split("_")) or "SynaxWidget"
        return (
            f"import React from 'react';\n\n"
            f"export function {cls}({{ items = [] }}) {{\n"
            f"  return (\n"
            f"    <section data-synax=\"{safe_name}\">\n"
            f"      <h2>{cls}</h2>\n"
            f"      <p>{desc}</p>\n"
            f"      <ul>{{items.map((v, i) => <li key={{i}}>{{Math.max(0, v)}}</li>)}}</ul>\n"
            f"    </section>\n"
            f"  );\n"
            f"}}\n"
        )
    raise SynaxRuntimeError(f"Unsupported polyglot target language: {lang}")


_SAFE_NODES = (
    ast.Expression, ast.Constant, ast.Name, ast.Load, ast.BoolOp, ast.boolop, ast.BinOp, ast.operator,
    ast.UnaryOp, ast.unaryop, ast.Compare, ast.cmpop, ast.IfExp, ast.Call, ast.keyword, ast.Starred,
    ast.Attribute, ast.Subscript, ast.Slice, ast.List, ast.Tuple, ast.Dict, ast.Set,
)


def _compile_expr(py_expr: str) -> Any:
    """Compile an expression only if it cannot reach Python internals (`__class__`, `str.format`, ...)."""
    tree = ast.parse(py_expr, mode="eval")
    for node in ast.walk(tree):
        name = node.attr if isinstance(node, ast.Attribute) else node.id if isinstance(node, ast.Name) else ""
        if isinstance(node, ast.keyword):
            name = node.arg or ""
        if not isinstance(node, _SAFE_NODES) or name.startswith("_") or name in ("format", "format_map", "mro"):
            raise SynaxRuntimeError(f"Expression not allowed: {py_expr}")
    return compile(tree, "<synax>", "eval")


class _Namespace:
    def __init__(self, funcs: Dict[str, Callable[..., Any]]) -> None:
        self._funcs = funcs

    def __getattr__(self, item: str) -> Callable[..., Any]:
        if item in self._funcs:
            return self._funcs[item]
        raise AttributeError(item)


class SynaxProgramRuntime:
    """Safe, bounded interpreter for `synax 2.0` `program` files."""

    def __init__(self, workspace_root: Path | str | None = None, max_steps: int = 50_000) -> None:
        self.workspace_root = Path(workspace_root or os.getcwd()).resolve()
        self.max_steps = max_steps

    def _resolve_path(self, raw_path: str) -> Path:
        p = Path(raw_path)
        target = (p if p.is_absolute() else (self.workspace_root / p)).resolve()
        try:
            target.relative_to(self.workspace_root)
        except ValueError as exc:
            raise SynaxRuntimeError(
                f"Sandboxed FS access denied outside workspace: {raw_path}"
            ) from exc
        return target

    def _build_builtins(self, outputs: List[str]) -> Dict[str, Any]:
        def _sx_print(*args: Any) -> None:
            line = " ".join(
                json.dumps(a, ensure_ascii=False) if isinstance(a, (dict, list)) else str(a)
                for a in args
            )
            outputs.append(line)

        def _fs_read(path: str) -> str:
            return self._resolve_path(str(path)).read_text(encoding="utf-8")

        def _fs_write(path: str, content: Any) -> int:
            t = self._resolve_path(str(path))
            t.parent.mkdir(parents=True, exist_ok=True)
            txt = str(content)
            t.write_text(txt, encoding="utf-8")
            return len(txt)

        def _fs_append(path: str, content: Any) -> int:
            t = self._resolve_path(str(path))
            t.parent.mkdir(parents=True, exist_ok=True)
            txt = str(content)
            with t.open("a", encoding="utf-8") as fh:
                fh.write(txt)
            return len(txt)

        def _fs_exists(path: str) -> bool:
            return self._resolve_path(str(path)).exists()

        def _fs_list(path: str = ".") -> List[str]:
            t = self._resolve_path(str(path))
            if not t.is_dir():
                return []
            return sorted(p.name for p in t.iterdir())

        def _smz_zip(text: Any) -> str:
            raw = str(text).encode("utf-8")
            return base64.b64encode(zlib.compress(raw, level=9)).decode("ascii")

        def _smz_unzip(b64_text: str) -> str:
            raw = zlib.decompress(base64.b64decode(str(b64_text).encode("ascii")))
            return raw.decode("utf-8")

        def _smz_pack_zip(src_path: str, out_zip: str) -> Dict[str, Any]:
            src = self._resolve_path(src_path)
            dst = self._resolve_path(out_zip)
            dst.parent.mkdir(parents=True, exist_ok=True)
            count = 0
            with zipfile.ZipFile(dst, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
                if src.is_file():
                    zf.write(src, arcname=src.name)
                    count = 1
                elif src.is_dir():
                    for f in sorted(src.rglob("*")):
                        if f.is_file() and not f.is_symlink():
                            zf.write(f, arcname=str(f.relative_to(src)))
                            count += 1
            return {"zip_path": str(dst.relative_to(self.workspace_root)), "files": count, "bytes": dst.stat().st_size}

        def _smz_remember(text: str, anchor: str = "") -> Dict[str, Any]:
            from synaptic_memory import SynapticMemoryEngine
            db = self.workspace_root / ".synax_program_memory.json.gz"
            return SynapticMemoryEngine(db_path=db).encode(str(text), anchor=str(anchor))

        def _smz_recall(query: str, top_k: int = 3) -> List[Dict[str, Any]]:
            from synaptic_memory import SynapticMemoryEngine
            db = self.workspace_root / ".synax_program_memory.json.gz"
            return SynapticMemoryEngine(db_path=db).recall(str(query), top_k=int(top_k))

        return {
            "print": _sx_print,
            "len": len,
            "str": str,
            "int": int,
            "float": float,
            "range": range,
            "sum": sum,
            "min": min,
            "max": max,
            "abs": abs,
            "round": round,
            "true": True,
            "false": False,
            "null": None,
            "fs": _Namespace({
                "read": _fs_read,
                "write": _fs_write,
                "append": _fs_append,
                "exists": _fs_exists,
                "list": _fs_list,
            }),
            "smz": _Namespace({
                "zip": _smz_zip,
                "unzip": _smz_unzip,
                "pack_zip": _smz_pack_zip,
                "remember": _smz_remember,
                "recall": _smz_recall,
            }),
            "poly": _Namespace({
                "emit": emit_polyglot,
            }),
        }

    def execute(self, source: str) -> ProgramResult:
        clean = _strip_comments(source).strip()
        prog_name = "main"
        body = clean

        m_hdr = re.match(r"^(?:synax\s+2\.0\s+)?program\s+([A-Za-z_][A-Za-z0-9_]*)\s*\{", clean)
        if m_hdr:
            prog_name = m_hdr.group(1)
            open_idx = clean.find("{", m_hdr.start())
            close_idx = _find_matching_brace(clean, open_idx)
            body = clean[open_idx + 1:close_idx]
        else:
            body = re.sub(r"^synax\s+2\.0\s*", "", clean).strip()

        outputs: List[str] = []
        builtins = self._build_builtins(outputs)
        env: Dict[str, Any] = {}
        immutables: set[str] = set()
        steps = [0]

        def eval_expr(expr: str, local_env: Dict[str, Any]) -> Any:
            py_expr = expr.strip()
            py_expr = re.sub(r"&&", " and ", py_expr)
            py_expr = re.sub(r"\|\|", " or ", py_expr)
            scope = {**builtins, **env, **local_env}
            return eval(_compile_expr(py_expr), {"__builtins__": {}}, scope)

        def exec_block(block_src: str, local_env: Dict[str, Any]) -> None:
            for stmt in _split_statements(block_src):
                steps[0] += 1
                if steps[0] > self.max_steps:
                    raise SynaxRuntimeError(f"Execution exceeded max_steps ({self.max_steps}).")

                if stmt.startswith("fn "):
                    m_fn = re.match(r"^fn\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)\s*\{", stmt)
                    if not m_fn:
                        raise SynaxRuntimeError(f"Invalid fn declaration: {stmt}")
                    fn_name = m_fn.group(1)
                    params = [p.strip().split(":")[0].strip() for p in m_fn.group(2).split(",") if p.strip()]
                    o_idx = stmt.find("{", m_fn.start())
                    c_idx = _find_matching_brace(stmt, o_idx)
                    fn_body = stmt[o_idx + 1:c_idx]

                    def _fn_impl(*args: Any, _params=params, _body=fn_body) -> Any:
                        fn_scope = dict(zip(_params, args))
                        try:
                            exec_block(_body, fn_scope)
                        except _ReturnSignal as ret:
                            return ret.value
                        return None

                    env[fn_name] = _fn_impl
                    continue

                if stmt.startswith("let ") or stmt.startswith("mut "):
                    is_mut = stmt.startswith("mut ")
                    rest = stmt[4:].strip()
                    if "=" not in rest:
                        raise SynaxRuntimeError(f"Expected '=' in declaration: {stmt}")
                    lhs, rhs = rest.split("=", 1)
                    var_name = lhs.split(":", 1)[0].strip()
                    val = eval_expr(rhs, local_env)
                    if local_env is not env and var_name in local_env:
                        local_env[var_name] = val
                    else:
                        env[var_name] = val
                    if not is_mut:
                        immutables.add(var_name)
                    else:
                        immutables.discard(var_name)
                    continue

                if stmt.startswith("return"):
                    expr_part = stmt[6:].strip()
                    val = eval_expr(expr_part, local_env) if expr_part else None
                    raise _ReturnSignal(val)

                if stmt.startswith("if ") or stmt.startswith("if("):
                    o_idx = stmt.find("{")
                    if o_idx == -1:
                        raise SynaxRuntimeError(f"Invalid if statement: {stmt}")
                    cond_str = stmt[2:o_idx].strip()
                    c_idx = _find_matching_brace(stmt, o_idx)
                    then_body = stmt[o_idx + 1:c_idx]
                    after = stmt[c_idx + 1:].strip()
                    else_body = ""
                    if after.startswith("else"):
                        e_open = after.find("{")
                        if e_open != -1:
                            e_close = _find_matching_brace(after, e_open)
                            else_body = after[e_open + 1:e_close]
                    if eval_expr(cond_str, local_env):
                        exec_block(then_body, local_env)
                    elif else_body:
                        exec_block(else_body, local_env)
                    continue

                if stmt.startswith("while ") or stmt.startswith("while("):
                    o_idx = stmt.find("{")
                    if o_idx == -1:
                        raise SynaxRuntimeError(f"Invalid while loop: {stmt}")
                    cond_str = stmt[5:o_idx].strip()
                    c_idx = _find_matching_brace(stmt, o_idx)
                    loop_body = stmt[o_idx + 1:c_idx]
                    while eval_expr(cond_str, local_env):
                        steps[0] += 1
                        if steps[0] > self.max_steps:
                            raise SynaxRuntimeError(f"While loop exceeded max_steps ({self.max_steps}).")
                        exec_block(loop_body, local_env)
                    continue

                if stmt.startswith("for "):
                    m_for = re.match(r"^for\s+([A-Za-z_][A-Za-z0-9_]*)\s+in\s+(.+?)\s*\{", stmt, re.DOTALL)
                    if not m_for:
                        raise SynaxRuntimeError(f"Invalid for loop: {stmt}")
                    loop_var = m_for.group(1)
                    iter_expr = m_for.group(2).strip()
                    o_idx = stmt.find("{", m_for.start())
                    c_idx = _find_matching_brace(stmt, o_idx)
                    loop_body = stmt[o_idx + 1:c_idx]
                    if ".." in iter_expr and not iter_expr.startswith('"'):
                        a_str, b_str = iter_expr.split("..", 1)
                        iterable = range(int(eval_expr(a_str, local_env)), int(eval_expr(b_str, local_env)))
                    else:
                        iterable = eval_expr(iter_expr, local_env)
                    for item in iterable:
                        steps[0] += 1
                        if steps[0] > self.max_steps:
                            raise SynaxRuntimeError(f"For loop exceeded max_steps ({self.max_steps}).")
                        local_env[loop_var] = item
                        exec_block(loop_body, local_env)
                    continue

                # Assignment (`x = expr`) vs expression call (`print(...)`)
                m_assign = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=(?!=)\s*(.+)$", stmt, re.DOTALL)
                if m_assign:
                    vname = m_assign.group(1)
                    if vname in immutables:
                        raise SynaxRuntimeError(f"Cannot reassign immutable variable '{vname}'. Declare with `mut {vname} = ...`.")
                    val = eval_expr(m_assign.group(2), local_env)
                    if local_env is not env and vname in local_env:
                        local_env[vname] = val
                    else:
                        env[vname] = val
                    continue

                eval_expr(stmt, local_env)

        ret_val = None
        try:
            exec_block(body, env)
        except _ReturnSignal as ret:
            ret_val = ret.value

        serializable_vars = {
            k: v for k, v in env.items()
            if not callable(v) and not isinstance(v, _Namespace)
        }
        return ProgramResult(
            program_name=prog_name,
            outputs=outputs,
            return_value=ret_val,
            steps_executed=steps[0],
            variables=serializable_vars,
        )
