"""
POST /api/v1/code/visualize

Simulation-based execution visualizer.
Does NOT run real Python — parses and simulates variable state changes safely.
"""

import ast
import re
from typing import Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()


# ─────────────────────────────────────────────
# Request / Response Models
# ─────────────────────────────────────────────

class VisualizeRequest(BaseModel):
    code: str


class ExecutionStep(BaseModel):
    line: int
    code: str
    variables: dict[str, Any]
    action: str          # "assign" | "call" | "condition" | "loop" | "return" | "import" | "comment" | "unknown"
    note: str = ""       # Beginner-friendly explanation of this step
    branch_taken: str | None = None   # "true" / "false" for if/else
    loop_iteration: int | None = None # iteration count for loops


class VisualizeResponse(BaseModel):
    steps: list[ExecutionStep]
    summary: str
    total_steps: int


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

_SAFE_BUILTINS = {
    "range": range, "len": len, "list": list, "tuple": tuple,
    "dict": dict, "set": set, "int": int, "float": float,
    "str": str, "bool": bool, "abs": abs, "max": max, "min": min,
    "sum": sum, "round": round, "enumerate": enumerate, "zip": zip,
    "sorted": sorted, "reversed": reversed, "print": lambda *a: None,
    "True": True, "False": False, "None": None,
}

def _safe_eval(expr: str, env: dict) -> Any:
    """Evaluate a simple expression against the current variable environment."""
    try:
        return eval(
            compile(ast.parse(expr, mode="eval"), "<expr>", "eval"),
            {"__builtins__": _SAFE_BUILTINS},
            env,
        )
    except Exception:
        return f"<could not evaluate: {expr}>"


def _friendly_value(val: Any) -> str:
    """Human-readable description for a value."""
    if isinstance(val, str):
        return f'"{val}"'
    return str(val)


def _describe_action(action: str, node: ast.stmt, env: dict) -> str:
    """Generate a beginner-friendly note for each step."""
    if action == "assign":
        if isinstance(node, ast.Assign):
            targets = [ast.unparse(t) for t in node.targets]
            val = _safe_eval(ast.unparse(node.value), env)
            return f"📦 We create a box called '{', '.join(targets)}' and put the value {_friendly_value(val)} inside it."
        elif isinstance(node, ast.AugAssign):
            target = ast.unparse(node.target)
            val = env.get(target, "?")
            return f"🔄 We update '{target}' — its new value is {_friendly_value(val)}."
    elif action == "call":
        return "📣 We're calling a function to do some work."
    elif action == "condition":
        return "🔀 We check a condition — the code will follow one of two paths."
    elif action == "loop":
        return "🔁 We start repeating a block of code (a loop)."
    elif action == "return":
        return "↩️ The function is done and sends back a result."
    elif action == "import":
        return "📥 We bring in a toolbox (module) to use its tools."
    elif action == "comment":
        return "💬 This is a note for the programmer — Python ignores it."
    return "⚙️ Python executes this line."


# ─────────────────────────────────────────────
# Core Simulator
# ─────────────────────────────────────────────

def simulate_execution(code: str) -> list[ExecutionStep]:
    steps: list[ExecutionStep] = []
    lines = code.splitlines()
    env: dict[str, Any] = {}

    # Try AST-based simulation first
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        raise HTTPException(status_code=400, detail=f"Syntax error in code: {e}")

    # Map: line_number -> AST node
    # We walk top-level statements only (handles most beginner code)
    def process_node(node: ast.stmt, loop_iter: int | None = None):
        line_no = getattr(node, "lineno", None)
        if line_no is None or line_no > len(lines):
            return

        raw_code = lines[line_no - 1].strip()
        action = "unknown"
        branch = None

        # ── IMPORT ──────────────────────────────
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            action = "import"
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.asname or alias.name
                    env[name] = f"<module '{alias.name}'>"
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    name = alias.asname or alias.name
                    env[name] = f"<from '{node.module}'>"

        # ── ASSIGNMENT ──────────────────────────
        elif isinstance(node, ast.Assign):
            action = "assign"
            try:
                val = _safe_eval(ast.unparse(node.value), env)
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        env[target.id] = val
                    elif isinstance(target, ast.Tuple):
                        if isinstance(val, (tuple, list)) and len(val) == len(target.elts):
                            for t, v in zip(target.elts, val):
                                if isinstance(t, ast.Name):
                                    env[t.id] = v
            except Exception:
                pass

        elif isinstance(node, ast.AugAssign):
            action = "assign"
            try:
                target_name = ast.unparse(node.target)
                new_val = _safe_eval(ast.unparse(node), env)
                env[target_name] = new_val
            except Exception:
                try:
                    # fallback: re-eval manually
                    op_map = {
                        ast.Add: "+", ast.Sub: "-", ast.Mult: "*",
                        ast.Div: "/", ast.Mod: "%", ast.Pow: "**",
                    }
                    op = op_map.get(type(node.op), "+")
                    target_name = ast.unparse(node.target)
                    expr = f"{target_name} {op} {ast.unparse(node.value)}"
                    env[target_name] = _safe_eval(expr, env)
                except Exception:
                    pass

        elif isinstance(node, ast.AnnAssign) and node.value:
            action = "assign"
            try:
                val = _safe_eval(ast.unparse(node.value), env)
                if isinstance(node.target, ast.Name):
                    env[node.target.id] = val
            except Exception:
                pass

        # ── FUNCTION CALL (expr statement) ──────
        elif isinstance(node, ast.Expr):
            action = "call"

        # ── FUNCTION DEF ────────────────────────
        elif isinstance(node, ast.FunctionDef):
            action = "call"
            env[node.name] = f"<function '{node.name}'>"

        # ── CLASS DEF ───────────────────────────
        elif isinstance(node, ast.ClassDef):
            action = "call"
            env[node.name] = f"<class '{node.name}'>"

        # ── IF / ELSE ───────────────────────────
        elif isinstance(node, ast.If):
            action = "condition"
            try:
                result = bool(_safe_eval(ast.unparse(node.test), env))
                branch = "true" if result else "false"
            except Exception:
                branch = "unknown"

            step = ExecutionStep(
                line=line_no,
                code=raw_code,
                variables=dict(env),
                action=action,
                note=_describe_action(action, node, env),
                branch_taken=branch,
            )
            steps.append(step)

            # Recurse into taken branch
            taken = node.body if branch in ("true", "unknown") else node.orelse
            for child in taken:
                process_node(child)
            return  # Skip duplicate step append below

        # ── FOR LOOP ─────────────────────────────
        elif isinstance(node, ast.For):
            action = "loop"
            try:
                iter_val = _safe_eval(ast.unparse(node.iter), env)
                items = list(iter_val)
            except Exception:
                items = []

            step = ExecutionStep(
                line=line_no,
                code=raw_code,
                variables=dict(env),
                action=action,
                note=f"🔁 Starting a loop — will repeat {len(items)} time(s).",
                loop_iteration=0,
            )
            steps.append(step)

            for i, item in enumerate(items):
                if isinstance(node.target, ast.Name):
                    env[node.target.id] = item
                for child in node.body:
                    child_step = ExecutionStep(
                        line=getattr(child, "lineno", line_no),
                        code=lines[getattr(child, "lineno", line_no) - 1].strip() if getattr(child, "lineno", line_no) <= len(lines) else "",
                        variables=dict(env),
                        action="assign",
                        note=f"🔁 Loop iteration {i + 1}: {ast.unparse(node.target)} = {_friendly_value(item)}",
                        loop_iteration=i + 1,
                    )
                    steps.append(child_step)
                    process_node(child, loop_iter=i + 1)
            return

        # ── WHILE LOOP ───────────────────────────
        elif isinstance(node, ast.While):
            action = "loop"
            MAX_ITER = 10  # safety cap for simulation
            iteration = 0

            step = ExecutionStep(
                line=line_no,
                code=raw_code,
                variables=dict(env),
                action=action,
                note="🔁 Starting a while loop — repeats as long as condition is true.",
                loop_iteration=0,
            )
            steps.append(step)

            while iteration < MAX_ITER:
                try:
                    cond = bool(_safe_eval(ast.unparse(node.test), env))
                except Exception:
                    break
                if not cond:
                    break
                iteration += 1
                for child in node.body:
                    process_node(child, loop_iter=iteration)
            return

        # ── RETURN ───────────────────────────────
        elif isinstance(node, ast.Return):
            action = "return"
            if node.value:
                try:
                    ret_val = _safe_eval(ast.unparse(node.value), env)
                    env["__return__"] = ret_val
                except Exception:
                    pass

        note = _describe_action(action, node, env)

        step = ExecutionStep(
            line=line_no,
            code=raw_code,
            variables=dict(env),
            action=action,
            note=note,
            branch_taken=branch,
            loop_iteration=loop_iter,
        )
        steps.append(step)

    for node in ast.walk(tree):
        if isinstance(node, ast.Module):
            for child in node.body:
                process_node(child)
            break

    return steps


# ─────────────────────────────────────────────
# Endpoint
# ─────────────────────────────────────────────

@router.post("/visualize", response_model=VisualizeResponse)
def visualize_code(request: VisualizeRequest):
    """
    Simulate Python code execution step-by-step.
    Returns variable state at each line for visualization.
    """
    if not request.code.strip():
        raise HTTPException(status_code=400, detail="Code cannot be empty.")

    steps = simulate_execution(request.code)

    summary = (
        f"✅ Simulated {len(steps)} execution step(s). "
        f"Final variables: {', '.join(f'{k}={v}' for k, v in steps[-1].variables.items()) if steps else 'none'}"
    )

    return VisualizeResponse(steps=steps, summary=summary, total_steps=len(steps))