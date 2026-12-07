import json

import pytest

from tools import TOOLS, calculator, current_datetime, lookup_order, run_tool


@pytest.mark.parametrize(
    "expr, expected",
    [("2 + 3 * 4", 14), ("(120 * 3) / 4", 90.0), ("2 ** 10", 1024), ("-7 // 2", -4), ("0.1 + 0.2", 0.3)],
)
def test_calculator(expr, expected):
    assert calculator(expr)["result"] == expected


@pytest.mark.parametrize("expr", ["__import__('os').system('dir')", "open('x')", "a + 1", "9 ** 999999", "1 / 0"])
def test_calculator_refuses_unsafe_or_bad_input(expr):
    assert "error" in calculator(expr)


def test_lookup_order():
    assert lookup_order(" a1002 ")["status"] == "shipped"
    assert "error" in lookup_order("Z9999")


def test_current_datetime():
    result = current_datetime(2)
    assert len(result["datetime"]) == 16 and result["utc_offset_hours"] == 2


def test_run_tool_handles_bad_calls():
    assert "error" in json.loads(run_tool("nope", "{}"))
    assert "error" in json.loads(run_tool("calculator", "not json"))
    assert "error" in json.loads(run_tool("calculator", '{"wrong": 1}'))


def test_every_tool_has_name_description_parameters():
    for tool in TOOLS:
        fn = tool["function"]
        assert fn["name"] and fn["description"] and fn["parameters"]["type"] == "object"
