from __future__ import annotations

from ast_nodes import (
    AssignmentStmt, BinaryExpr, BlockStmt, BreakStmt, CallExpr, ExprStmt,
    ForeachStmt, ForStmt, IfStmt, LiteralExpr, MemberAccessExpr, MethodDecl,
    NameExpr, NewExpr, Program, ReturnStmt, Statement, SwitchLabelKind, SwitchStmt,
    TryCatchStmt, UnaryExpr, VarDeclStmt, WhileStmt,
)
from typesys import TypeInfo


class EmitterBuffer:
    """Stores generated lines with deterministic indentation."""

    def __init__(self) -> None:
        """Start an empty output buffer at top-level indentation."""
        self.indent_level = 0
        self.lines: list[str] = []

    def write_line(self, text: str = "") -> None:
        """Append one generated line, applying the current indentation."""
        if text:
            self.lines.append(" " * (self.indent_level * 4) + text)
        else:
            self.lines.append("")

    def indent(self) -> None:
        """Increase indentation before emitting nested block content."""
        self.indent_level += 1

    def dedent(self) -> None:
        """Decrease indentation without allowing it to become negative."""
        self.indent_level = max(0, self.indent_level - 1)

    def text(self) -> str:
        """Return the complete generated source with a trailing newline."""
        return "\n".join(self.lines) + "\n"


class CppEmitter:
    """Formats the analysed AST as C++ source text."""

    PRECEDENCE = {
        "||": 1,
        "&&": 2,
        "==": 3,
        "!=": 3,
        "<": 4,
        "<=": 4,
        ">": 4,
        ">=": 4,
        "+": 5,
        "-": 5,
        "*": 6,
        "/": 6,
        "%": 6,
    }

    def __init__(self) -> None:
        """Create a fresh buffer for one C++ emission pass."""
        self.buf = EmitterBuffer()

    def emit(self, program: Program) -> str:
        """Emit all methods in the analysed program as C++ source text."""
        for index, method in enumerate(program.methods):
            if index > 0:
                self.buf.write_line()
            self._emit_method(method)
        return self.buf.text()

    def _emit_method(self, method: MethodDecl) -> None:
        """Write a C++ method signature and its translated body."""
        params = ", ".join(f"{typ.to_cpp()} {name}" for typ, name in method.params)
        self.buf.write_line(f"{method.return_type.to_cpp()} {method.name}({params})")
        self._emit_block(method.body)

    # ------------------------------------------------------------------
    # Statements
    # ------------------------------------------------------------------
    def _emit_block(self, block: BlockStmt) -> None:
        """Emit a brace-delimited block and each statement it contains."""
        self.buf.write_line("{")
        self.buf.indent()
        for stmt in block.statements:
            self._emit_statement(stmt)
        self.buf.dedent()
        self.buf.write_line("}")

    def _emit_embedded_statement(self, stmt: Statement) -> None:
        """Emit a control-flow body, wrapping single statements in braces."""
        if isinstance(stmt, BlockStmt):
            self._emit_block(stmt)
        else:
            self.buf.write_line("{")
            self.buf.indent()
            self._emit_statement(stmt)
            self.buf.dedent()
            self.buf.write_line("}")

    def _emit_statement(self, stmt: Statement) -> None:
        """Translate one AST statement into its C++ statement form."""
        if isinstance(stmt, BlockStmt):
            self._emit_block(stmt)
        elif isinstance(stmt, VarDeclStmt):
            self.buf.write_line(self._emit_var_decl(stmt) + ";")
        elif isinstance(stmt, AssignmentStmt):
            self.buf.write_line(self._emit_assignment(stmt) + ";")
        elif isinstance(stmt, ExprStmt):
            self.buf.write_line(self._emit_call_stmt(stmt.expression) + ";")
        elif isinstance(stmt, ReturnStmt):
            if stmt.value is None:
                self.buf.write_line("return;")
            else:
                self.buf.write_line(f"return {self._emit_expr(stmt.value)};")
        elif isinstance(stmt, BreakStmt):
            self.buf.write_line("break;")
        elif isinstance(stmt, IfStmt):
            self.buf.write_line(f"if({self._emit_expr(stmt.condition)})")
            self._emit_embedded_statement(stmt.then_branch)
            if stmt.else_branch is not None:
                self.buf.write_line("else")
                self._emit_embedded_statement(stmt.else_branch)
        elif isinstance(stmt, WhileStmt):
            self.buf.write_line(f"while({self._emit_expr(stmt.condition)})")
            self._emit_embedded_statement(stmt.body)
        elif isinstance(stmt, ForStmt):
            init = "" if stmt.initializer is None else self._emit_for_part(stmt.initializer)
            cond = "" if stmt.condition is None else self._emit_expr(stmt.condition)
            update = "" if stmt.update is None else self._emit_assignment(stmt.update)
            self.buf.write_line(f"for({init}; {cond}; {update})")
            self._emit_embedded_statement(stmt.body)
        elif isinstance(stmt, ForeachStmt):
            if stmt.item_type.is_var:
                item_type = "auto"
            else:
                item_type = stmt.item_type.to_cpp()
            self.buf.write_line(f"for({item_type} {stmt.item_name} : {self._emit_expr(stmt.collection)})")
            self._emit_embedded_statement(stmt.body)
        elif isinstance(stmt, TryCatchStmt):
            self.buf.write_line("try")
            self._emit_block(stmt.try_block)
            self.buf.write_line(f"catch(const std::exception& {stmt.exception_name})")
            self._emit_block(stmt.catch_block)
        elif isinstance(stmt, SwitchStmt):
            self.buf.write_line(f"switch({self._emit_expr(stmt.expression)})")
            self.buf.write_line("{")
            self.buf.indent()
            for section in stmt.sections:
                if section.label.kind == SwitchLabelKind.CASE:
                    self.buf.write_line(f"case {self._emit_expr(section.label.value)}:")
                else:
                    self.buf.write_line("default:")
                self.buf.indent()
                for nested in section.statements:
                    self._emit_statement(nested)
                self.buf.dedent()
            self.buf.dedent()
            self.buf.write_line("}")
        else:
            raise TypeError(f"Unsupported statement {type(stmt).__name__}")

    def _emit_for_part(self, stmt: Statement) -> str:
        """Emit the initializer or update fragment used inside a for header."""
        if isinstance(stmt, VarDeclStmt):
            return self._emit_var_decl(stmt)
        if isinstance(stmt, AssignmentStmt):
            return self._emit_assignment(stmt)
        raise TypeError("Unsupported for initializer")

    def _emit_var_decl(self, stmt: VarDeclStmt) -> str:
        """Emit a variable declaration, including C# constructor rewrites."""
        typ = stmt.inferred_type if stmt.declared_type.is_var and stmt.inferred_type else stmt.declared_type
        cpp_type = typ.to_cpp()

        # SomeClass obj = new SomeClass(a,b); -> SomeClass obj(a,b);
        # List<T> vec = new List<T>(); -> std::vector<T> vec;
        if isinstance(stmt.initializer, NewExpr):
            init = stmt.initializer
            if init.type_info == typ:
                args = ", ".join(self._emit_expr(arg) for arg in init.args)
                if typ.is_list and not args:
                    return f"{cpp_type} {stmt.name}"
                return f"{cpp_type} {stmt.name}({args})"

        if stmt.initializer is None:
            return f"{cpp_type} {stmt.name}"
        return f"{cpp_type} {stmt.name} = {self._emit_expr(stmt.initializer)}"

    def _emit_assignment(self, stmt: AssignmentStmt) -> str:
        """Emit a plain assignment expression without the trailing semicolon."""
        return f"{self._emit_expr(stmt.target)} = {self._emit_expr(stmt.value)}"

    def _emit_call_stmt(self, expr: CallExpr) -> str:
        """Emit method-call statements, mapping known C# calls to C++."""
        if self._is_console_writeline(expr):
            arg = self._emit_expr(expr.args[0]) if expr.args else ""
            return f"std::cout << {arg} << std::endl"
        if isinstance(expr.callee, MemberAccessExpr) and expr.callee.member == "Add":
            return f"{self._emit_expr(expr.callee.target)}.push_back({', '.join(self._emit_expr(a) for a in expr.args)})"
        return self._emit_expr(expr)

    # ------------------------------------------------------------------
    # Expressions
    # ------------------------------------------------------------------
    def _emit_expr(self, expr, parent_prec: int = 0) -> str:
        """Emit an expression and add parentheses when precedence requires."""
        if isinstance(expr, LiteralExpr):
            return expr.lexeme
        if isinstance(expr, NameExpr):
            return expr.name
        if isinstance(expr, MemberAccessExpr):
            if expr.member == "Message":
                return f"{self._emit_expr(expr.target, 8)}.what()"
            return f"{self._emit_expr(expr.target, 8)}.{expr.member}"
        if isinstance(expr, CallExpr):
            if self._is_console_writeline(expr):
                arg = self._emit_expr(expr.args[0]) if expr.args else ""
                return f"std::cout << {arg} << std::endl"
            if isinstance(expr.callee, MemberAccessExpr) and expr.callee.member == "Add":
                return f"{self._emit_expr(expr.callee.target)}.push_back({', '.join(self._emit_expr(a) for a in expr.args)})"
            return f"{self._emit_expr(expr.callee, 8)}({', '.join(self._emit_expr(a) for a in expr.args)})"
        if isinstance(expr, NewExpr):
            args = ", ".join(self._emit_expr(arg) for arg in expr.args)
            return f"{expr.type_info.to_cpp()}({args})"
        if isinstance(expr, UnaryExpr):
            text = f"{expr.operator}{self._emit_expr(expr.operand, 7)}"
            return f"({text})" if 7 < parent_prec else text
        if isinstance(expr, BinaryExpr):
            prec = self.PRECEDENCE[expr.operator]
            left = self._emit_expr(expr.left, prec)
            # left-associative operators: the right child needs tighter parent precedence.
            right = self._emit_expr(expr.right, prec + 1)
            text = f"{left} {expr.operator} {right}"
            return f"({text})" if prec < parent_prec else text
        raise TypeError(f"Unsupported expression {type(expr).__name__}")

    def _is_console_writeline(self, expr: CallExpr) -> bool:
        """Recognize Console.WriteLine calls for std::cout translation."""
        callee = expr.callee
        return (
            isinstance(callee, MemberAccessExpr)
            and callee.member == "WriteLine"
            and isinstance(callee.target, NameExpr)
            and callee.target.name == "Console"
        )
