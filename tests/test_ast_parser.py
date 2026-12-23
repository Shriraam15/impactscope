import pytest

from impactscope.impact.ast_parser import parse_python_file


def test_extract_functions_and_calls(tmp_path):
    source = tmp_path / "calculator.py"

    source.write_text(
        """
def calculate(price, quantity):
    return price * quantity

def checkout():
    total = calculate(100, 2)
    return total
""",
        encoding="utf-8",
    )

    functions = parse_python_file(source)

    assert len(functions) == 2

    calculate = functions[0]
    checkout = functions[1]

    assert calculate["name"] == "calculate"
    assert calculate["start_line"] == 2
    assert calculate["end_line"] == 3
    assert calculate["calls"] == []

    assert checkout["name"] == "checkout"
    assert "calculate" in checkout["calls"]


def test_extract_class_methods(tmp_path):
    source = tmp_path / "payment.py"

    source.write_text(
        """
def validate():
    return True

class Payment:
    def process(self):
        validate()
        return True
""",
        encoding="utf-8",
    )

    functions = parse_python_file(source)

    assert len(functions) == 2

    method = functions[1]

    assert method["name"] == "process"
    assert method["qualified_name"] == "Payment.process"
    assert "validate" in method["calls"]


def test_extract_nested_functions(tmp_path):
    source = tmp_path / "nested.py"

    source.write_text(
        """
def outer():
    def inner():
        print("Hello")

    inner()
""",
        encoding="utf-8",
    )

    functions = parse_python_file(source)

    assert len(functions) == 2
    assert functions[0]["qualified_name"] == "outer"
    assert functions[1]["qualified_name"] == "outer.inner"

    assert "print" not in functions[0]["calls"]
    assert "inner" in functions[0]["calls"]


def test_missing_file_raises_error(tmp_path):
    missing_file = tmp_path / "missing.py"

    with pytest.raises(FileNotFoundError):
        parse_python_file(missing_file)


def test_invalid_python_file_raises_syntax_error(tmp_path):
    source = tmp_path / "invalid.py"
    source.write_text("def broken(:", encoding="utf-8")

    with pytest.raises(SyntaxError):
        parse_python_file(source)
