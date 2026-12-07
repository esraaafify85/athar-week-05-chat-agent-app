import ast
import json
import operator
from datetime import datetime, timedelta, timezone
from pathlib import Path

ORDERS_FILE = Path(__file__).with_name("orders.json")

# the tool definitions sent to the model (OpenAI function-calling format)
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Evaluate an arithmetic expression. Supports + - * / // % ** and brackets.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "For example (120 * 3) / 4"},
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_order",
            "description": "Look up an order by its ID and return its customer, items, total and status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "Order ID like A1001"},
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "current_datetime",
            "description": "Get the current date, time and weekday.",
            "parameters": {
                "type": "object",
                "properties": {
                    "utc_offset_hours": {
                        "type": "number",
                        "description": "Hours from UTC, for example 2 for Cairo. Default 2.",
                    },
                },
                "required": [],
            },
        },
    },
]

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _eval(node):
    # walk the parsed expression and only allow numbers and the operators above, no eval()
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent too large")
        return OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval(node.operand))
    raise ValueError("only numbers and + - * / // % ** are allowed")


def calculator(expression):
    if len(expression) > 200:
        return {"error": "expression is too long"}
    try:
        result = _eval(ast.parse(expression, mode="eval").body)
    except ZeroDivisionError:
        return {"error": "division by zero"}
    except (SyntaxError, ValueError, OverflowError) as e:
        return {"error": f"can't calculate that: {e}"}
    return {"expression": expression, "result": round(result, 10) if isinstance(result, float) else result}


def lookup_order(order_id):
    orders = json.loads(ORDERS_FILE.read_text(encoding="utf-8"))
    order = orders.get(order_id.strip().upper())
    if order is None:
        return {"error": f"no order with ID {order_id}"}
    return {"order_id": order_id.strip().upper(), **order}


def current_datetime(utc_offset_hours=2):
    now = datetime.now(timezone(timedelta(hours=utc_offset_hours)))
    return {"datetime": now.strftime("%Y-%m-%d %H:%M"), "weekday": now.strftime("%A"), "utc_offset_hours": utc_offset_hours}


FUNCTIONS = {"calculator": calculator, "lookup_order": lookup_order, "current_datetime": current_datetime}


def run_tool(name, arguments_json):
    """Run one tool call from the model and return the result as a JSON string."""
    if name not in FUNCTIONS:
        return json.dumps({"error": f"unknown tool {name}"})
    try:
        args = json.loads(arguments_json or "{}")
        result = FUNCTIONS[name](**args)
    except (json.JSONDecodeError, TypeError) as e:
        result = {"error": f"bad arguments: {e}"}
    return json.dumps(result, ensure_ascii=False)
