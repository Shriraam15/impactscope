import ast
from pathlib import Path


class FunctionCallVisitor(ast.NodeVisitor):
    def __init__(self):
        self.calls = set()

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name):
            self.calls.add(node.func.id)
        elif isinstance(node.func, ast.Attribute):
            self.calls.add(node.func.attr)

        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        return

    def visit_AsyncFunctionDef(self, node):
        return

    def visit_ClassDef(self, node):
        return


class FunctionExtractor(ast.NodeVisitor):
    def __init__(self, file_path):
        self.file_path = str(file_path).replace("\\", "/")
        self.scope = []
        self.functions = []

    def visit_ClassDef(self, node):
        self.scope.append(node.name)

        for statement in node.body:
            self.visit(statement)

        self.scope.pop()

    def visit_FunctionDef(self, node):
        self._extract_function(node)

    def visit_AsyncFunctionDef(self, node):
        self._extract_function(node)

    def _extract_function(self, node):
        self.scope.append(node.name)
        qualified_name = ".".join(self.scope)

        call_visitor = FunctionCallVisitor()

        for statement in node.body:
            call_visitor.visit(statement)

        self.functions.append({
            "function_id": f"{self.file_path}::{qualified_name}",
            "name": node.name,
            "qualified_name": qualified_name,
            "file_path": self.file_path,
            "start_line": node.lineno,
            "end_line": node.end_lineno,
            "calls": sorted(call_visitor.calls),
        })

        for statement in node.body:
            self.visit(statement)

        self.scope.pop()


def parse_python_file(file_path, repo_root=None):
    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError(f"Python file not found: {file_path}")

    if file_path.suffix != ".py":
        raise ValueError("Only Python (.py) files can be parsed.")

    source_code = file_path.read_text(encoding="utf-8")
    syntax_tree = ast.parse(source_code, filename=str(file_path))

    if repo_root is not None:
        display_path = file_path.resolve().relative_to(
            Path(repo_root).resolve()
        )
    else:
        display_path = file_path.name

    extractor = FunctionExtractor(display_path)
    extractor.visit(syntax_tree)

    return extractor.functions
