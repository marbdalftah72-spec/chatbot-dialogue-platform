"""Safe arithmetic evaluation via AST (no eval)."""
from __future__ import annotations
import ast, operator, re

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
        ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos}

def _eval(node):
    if isinstance(node, ast.Expression): return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)): return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 64: raise ValueError("exponent too large")
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS: return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("unsupported expression")

def evaluate_expression(expr: str):
    expr = (expr or "").strip()
    if not expr or len(expr) > 200: raise ValueError("empty or too long")
    if not re.fullmatch(r"[0-9+\-*/().% ]+", expr): raise ValueError("invalid characters")
    result = _eval(ast.parse(expr, mode="eval"))
    if isinstance(result, float) and result.is_integer(): result = int(result)
    return result

_WORD_OPS = [("divided by","/"),("multiplied by","*"),("plus","+"),("minus","-"),("times","*"),("over","/")]
def extract_expression(text: str):
    t = (text or "").lower()
    t = re.sub(r"^(please\s+)?(calculate|compute|what is|what's|solve)\s+", "", t).strip(" ?")
    for w, sym in _WORD_OPS: t = t.replace(w, sym)
    t = t.replace("x", "*") if re.search(r"\d\s*x\s*\d", t) else t
    m = re.search(r"-?\d+(?:\.\d+)?(?:\s*[-+*/%]\s*-?\d+(?:\.\d+)?)+", t)
    if m: return m.group().strip()
    if re.fullmatch(r"-?\d+(?:\.\d+)?", t): return t
    return None

def calculate_from_text(text: str):
    expr = extract_expression(text)
    if expr is None: return None
    return evaluate_expression(expr)
