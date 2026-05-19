from __future__ import annotations

from dataclasses import dataclass, field

from ast_nodes import (
    AssignmentStmt, BinaryExpr, BlockStmt, BreakStmt, CallExpr, ExprStmt,
    ForeachStmt, ForStmt, IfStmt, LiteralExpr, LiteralKind, MemberAccessExpr,
    MethodDecl, NameExpr, NewExpr, Program, ReturnStmt, Statement, SwitchStmt,
    TryCatchStmt, UnaryExpr, VarDeclStmt, WhileStmt,
)
from diagnostics import error
from typesys import TypeInfo


@dataclass
class SymbolTable:
    """Stack of lexical scopes mapping identifiers to TypeInfo."""

    scopes: list[dict[str, TypeInfo]] = field(default_factory=lambda: [{}])

    def push(self) -> None:
        """Open a new lexical scope for nested declarations."""
        self.scopes.append({})

    def pop(self) -> None:
        """Close the current lexical scope after its statements are analysed."""
        self.scopes.pop()

    def declare(self, name: str, typ: TypeInfo) -> None:
        """Bind a variable or parameter name to its resolved type."""
        self.scopes[-1][name] = typ

    def lookup(self, name: str) -> TypeInfo | None:
        """Find the nearest visible declaration for an identifier."""
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None


class SemanticAnalyser:
    """Performs limited semantic analysis needed for translation."""

    def __init__(self) -> None:
        """Create the symbol table and reset method-level analysis state."""
        self.symbols = SymbolTable()
        self.current_return_type: TypeInfo | None = None

    def analyse(self, program: Program) -> Program:
        """Analyse every method and annotate the AST with inferred types."""
        for method in program.methods:
            self._analyse_method(method)
        return program  #returns the same obj with input, but changed some inferred types

    def _analyse_method(self, method: MethodDecl) -> None:
        """Analyse one method body with its parameters in scope."""
        self.current_return_type = method.return_type
        self.symbols.push()
        for typ, name in method.params:
            self.symbols.declare(name, typ)
        self._analyse_block(method.body, create_scope=False)
        self.symbols.pop()

    def _analyse_statement(self, stmt: Statement) -> None:
        """Dispatch semantic checks according to the concrete statement node."""
        if isinstance(stmt, BlockStmt):
            self._analyse_block(stmt, create_scope=True)
        elif isinstance(stmt, VarDeclStmt):
            self._analyse_var_decl(stmt)
        elif isinstance(stmt, AssignmentStmt):
            self._infer_expr(stmt.target)
            self._infer_expr(stmt.value)
        elif isinstance(stmt, ExprStmt):
            self._infer_expr(stmt.expression)
        elif isinstance(stmt, ReturnStmt):
            if stmt.value is not None:
                self._infer_expr(stmt.value)
        elif isinstance(stmt, BreakStmt):
            return
        elif isinstance(stmt, IfStmt):
            self._infer_expr(stmt.condition)
            self._analyse_statement(stmt.then_branch)
            if stmt.else_branch is not None:
                self._analyse_statement(stmt.else_branch)
        elif isinstance(stmt, WhileStmt):
            self._infer_expr(stmt.condition)
            self._analyse_statement(stmt.body)
        elif isinstance(stmt, ForStmt):
            self.symbols.push()
            if stmt.initializer is not None:
                self._analyse_statement(stmt.initializer)
            if stmt.condition is not None:
                self._infer_expr(stmt.condition)
            if stmt.update is not None:
                self._analyse_statement(stmt.update)
            self._analyse_statement(stmt.body)
            self.symbols.pop()
        elif isinstance(stmt, ForeachStmt):
            self._analyse_foreach(stmt)
        elif isinstance(stmt, TryCatchStmt):
            self._analyse_block(stmt.try_block, create_scope=True)
            self.symbols.push()
            self.symbols.declare(stmt.exception_name, TypeInfo.simple("Exception"))
            self._analyse_block(stmt.catch_block, create_scope=False)
            self.symbols.pop()
        elif isinstance(stmt, SwitchStmt):
            self._infer_expr(stmt.expression)
            self.symbols.push()
            for section in stmt.sections:
                for nested in section.statements:
                    self._analyse_statement(nested)
            self.symbols.pop()
        else:
            raise error(stmt.position, f"internal semantic error: unsupported statement {type(stmt).__name__}")

    def _analyse_block(self, block: BlockStmt, create_scope: bool) -> None:
        """Analyse all statements in a block, optionally adding a new scope."""
        if create_scope:
            self.symbols.push()
        for stmt in block.statements:
            self._analyse_statement(stmt)
        if create_scope:
            self.symbols.pop()

    def _analyse_var_decl(self, stmt: VarDeclStmt) -> None:
        """Resolve declaration types and infer var from initializers."""
        if stmt.initializer is not None:
            init_type = self._infer_expr(stmt.initializer)
        else:
            init_type = None

        if stmt.declared_type.is_var:
            if init_type is None:
                raise error(stmt.position, "cannot infer type for var without initializer")
            stmt.inferred_type = init_type
            self.symbols.declare(stmt.name, init_type)
        else:
            stmt.inferred_type = stmt.declared_type
            self.symbols.declare(stmt.name, stmt.declared_type)

    def _analyse_foreach(self, stmt: ForeachStmt) -> None:
        """Validate foreach collections and scope the loop item type."""
        collection_type = self._infer_expr(stmt.collection)
        if collection_type is None or not collection_type.is_list:
            raise error(stmt.collection.position, "foreach target must have List<T> or vector type")
        item_type = collection_type.args[0]
        stmt.resolved_item_type = item_type
        self.symbols.push()
        self.symbols.declare(stmt.item_name, item_type)
        self._analyse_statement(stmt.body)
        self.symbols.pop()

    def _infer_expr(self, expr) -> TypeInfo | None:
        """Infer the best known type for an expression and store it on the node."""
        if isinstance(expr, LiteralExpr):
            if expr.kind == LiteralKind.INT:
                expr.inferred_type = TypeInfo.simple("int")
            elif expr.kind == LiteralKind.DOUBLE:
                expr.inferred_type = TypeInfo.simple("double")
            elif expr.kind == LiteralKind.STRING:
                expr.inferred_type = TypeInfo.simple("string")
            elif expr.kind == LiteralKind.BOOL:
                expr.inferred_type = TypeInfo.simple("bool")
            elif expr.kind == LiteralKind.NULL:
                expr.inferred_type = None
            return expr.inferred_type

        if isinstance(expr, NameExpr):
            expr.inferred_type = self.symbols.lookup(expr.name)
            return expr.inferred_type

        if isinstance(expr, MemberAccessExpr):
            target_type = self._infer_expr(expr.target)
            if expr.member == "Message" and target_type and target_type.name == "Exception":
                expr.inferred_type = TypeInfo.simple("string")
                return expr.inferred_type
            expr.inferred_type = None
            return None

        if isinstance(expr, CallExpr):
            # Infer receiver first, then map known collection operations.
            if isinstance(expr.callee, MemberAccessExpr):
                receiver_type = self._infer_expr(expr.callee.target)
                for arg in expr.args:
                    self._infer_expr(arg)
                if expr.callee.member == "Add" and receiver_type and receiver_type.is_list:
                    expr.inferred_type = TypeInfo.simple("void")
                else:
                    # Unknown defined method: keep type unknown but legal in this subset.
                    expr.inferred_type = None
            else:
                self._infer_expr(expr.callee)
                for arg in expr.args:
                    self._infer_expr(arg)
                expr.inferred_type = None
            return expr.inferred_type

        if isinstance(expr, NewExpr):
            for arg in expr.args:
                self._infer_expr(arg)
            expr.inferred_type = expr.type_info
            return expr.inferred_type

        if isinstance(expr, UnaryExpr):
            operand_type = self._infer_expr(expr.operand)
            expr.inferred_type = TypeInfo.simple("bool") if expr.operator == "!" else operand_type
            return expr.inferred_type

        if isinstance(expr, BinaryExpr):
            left = self._infer_expr(expr.left)
            right = self._infer_expr(expr.right)
            if expr.operator in {"&&", "||", "==", "!=", "<", "<=", ">", ">="}:
                expr.inferred_type = TypeInfo.simple("bool")
            elif left and left.name == "double" or right and right.name == "double":
                expr.inferred_type = TypeInfo.simple("double")
            else:
                expr.inferred_type = left or right
            return expr.inferred_type

        return None
