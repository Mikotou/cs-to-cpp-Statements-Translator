from __future__ import annotations

from ast_nodes import (
    AssignmentStmt,
    BinaryExpr,
    BlockStmt,
    BreakStmt,
    CallExpr,
    ExprStmt,
    ForeachStmt,
    ForStmt,
    IfStmt,
    LiteralExpr,
    LiteralKind,
    MemberAccessExpr,
    MethodDecl,
    NameExpr,
    NewExpr,
    Program,
    ReturnStmt,
    Statement,
    SwitchLabel,
    SwitchLabelKind,
    SwitchSection,
    SwitchStmt,
    TryCatchStmt,
    UnaryExpr,
    VarDeclStmt,
    WhileStmt,
)
from diagnostics import error
from lexer import Lexer
from tokens import Token, TokenType
from typesys import TypeInfo


class Parser:
    """Recursive-descent parser with a small internal lookahead buffer.

    The parser accepts a method-level program: one or more simplified C# method
    declarations in the same file. It still rejects complete class or namespace
    declarations because they are outside the project scope.
    """

    MODIFIERS = {"public", "private", "protected"}
    BUILTIN_NORMAL_TYPES = {"bool", "int", "double", "string"}
    TYPE_START_KEYWORDS = {"bool", "int", "double", "string", "List", "var"}

    def __init__(self, lexer: Lexer):
        "initialize the parser with a lexer and an empty lookahead buffer"
        self.lexer = lexer
        self._lookahead: list[Token] = []#lookahead buffer

    def parse(self) -> Program:
        "parse the input into a method-level program"
        start = self.peek().position
        methods: list[MethodDecl] = []

        while self.peek().type != TokenType.EOF:
            if self.peek().lexeme == "class":
                raise error(self.peek().position, "unsupported construct: class declaration")
            if self.peek().lexeme == "namespace":
                raise error(self.peek().position, "unsupported construct: namespace declaration")
            if self.peek().lexeme == "using":
                raise error(self.peek().position, "unsupported construct: using directive")
            methods.append(self.parse_method())

        if not methods:
            raise error(start, "expected method declaration")

        return Program(start, methods)

    # ------------------------------------------------------------------
    # Lookahead helpers
    # ------------------------------------------------------------------
    def peek(self, offset: int = 0) -> Token:   #offset = 0 means current token
        "parser func; return the current or future token without consuming it"
        while len(self._lookahead) <= offset:
            self._lookahead.append(self.lexer.next_token())
        return self._lookahead[offset]

    #consume and return current token
    def advance(self) -> Token:
        "parser func; consume and return the current token"
        tok = self.peek(0)
        self._lookahead.pop(0)
        return tok

    def check(self, lexeme: str) -> bool:
        "check whether the current token matches a lexeme"
        return self.peek().lexeme == lexeme

    def match(self, lexeme: str) -> bool:
        "consume the current token if it matches a lexeme"
        if self.check(lexeme):
            self.advance()
            return True
        return False

    def expect(self, lexeme: str, message: str | None = None) -> Token:
        "consume an expected lexeme or report a parse error"
        if self.check(lexeme):
            return self.advance()
        raise error(self.peek().position, message or f"expected '{lexeme}'")

    def expect_identifier(self) -> Token:
        "consume an identifier token or report a parse error"
        tok = self.peek()
        if tok.type == TokenType.IDENTIFIER:
            return self.advance()
        raise error(tok.position, "expected identifier")

    # ------------------------------------------------------------------
    # Grammar: methods and types
    # ------------------------------------------------------------------
    def parse_method(self) -> MethodDecl:
        "parse a method declaration"
        start = self.peek().position
        modifier = None

        # if a func's modifier isn't in the MODIFIERS, it will be treated as a custom class
        if self.peek().lexeme in self.MODIFIERS:
            modifier = self.advance().lexeme

        return_type = self.parse_return_type()
        name = self.expect_identifier().lexeme

        self.expect("(")
        params: list[tuple[TypeInfo, str]] = []

        if not self.check(")"):
            params.append(self.parse_parameter())
            while self.match(","):
                params.append(self.parse_parameter())

        self.expect(")")
        body = self.parse_block()

        return MethodDecl(start, modifier, return_type, name, params, body)

    def parse_parameter(self) -> tuple[TypeInfo, str]:
        "parse one method parameter"
        typ = self.parse_normal_type()
        name = self.expect_identifier().lexeme
        return typ, name

    def parse_return_type(self) -> TypeInfo:
        "parse a method return type"
        if self.match("void"):
            return TypeInfo.simple("void")
        return self.parse_normal_type()

    def parse_decl_type(self) -> TypeInfo:
        "parse a variable declaration type"
        if self.match("var"):
            return TypeInfo.simple("var")
        return self.parse_normal_type()

    def parse_foreach_type(self) -> TypeInfo:
        "parse a foreach item type"
        if self.match("var"):
            return TypeInfo.simple("var")
        return self.parse_normal_type()

    def parse_normal_type(self) -> TypeInfo:
        "parse a non-void type name"
        tok = self.peek()

        if tok.lexeme == "List":
            self.advance()
            self.expect("<")
            inner = self.parse_normal_type()
            self.expect(">")
            return TypeInfo.list_of(inner)

        if tok.lexeme in self.BUILTIN_NORMAL_TYPES:
            return TypeInfo.simple(self.advance().lexeme)

        #customed identifier
        if tok.type == TokenType.IDENTIFIER:
            return TypeInfo.simple(self.advance().lexeme)

        raise error(tok.position, "expected type")

    # ------------------------------------------------------------------
    # Grammar: statements
    # ------------------------------------------------------------------
    def parse_block(self) -> BlockStmt:
        "parse a brace-delimited statement block"
        start = self.expect("{").position
        statements: list[Statement] = []

        while not self.check("}"):
            if self.peek().type == TokenType.EOF:
                raise error(self.peek().position, "expected '}' before end of file")
            statements.append(self.parse_statement())

        self.expect("}")
        return BlockStmt(start, statements)

    def parse_statement(self) -> Statement:
        "parse one statement"
        tok = self.peek()
        lex = tok.lexeme

        if lex == "{":
            return self.parse_block()

        if lex == "if":
            return self.parse_if()

        if lex == "switch":
            return self.parse_switch()

        if lex == "while":
            return self.parse_while()

        if lex == "for":
            return self.parse_for()

        if lex == "foreach":
            return self.parse_foreach()

        if lex == "try":
            return self.parse_try_catch()

        if lex == "return":
            return self.parse_return()

        if lex == "break":
            pos = self.advance().position
            self.expect(";", "expected ';' after break")
            return BreakStmt(pos)

        #here won't parse declaration in "for" block
        if self._starts_declaration():
            return self.parse_declaration_stmt()

        return self.parse_assignment_or_expr_stmt()

    def _starts_declaration(self) -> bool:
        "check whether the current tokens start a legal declaration"
        tok0 = self.peek(0)
        tok1 = self.peek(1)

        #normal declaration
        if tok0.lexeme in self.TYPE_START_KEYWORDS:
            return True

        #User-defined type declaration
        if tok0.type == TokenType.IDENTIFIER and tok1.type == TokenType.IDENTIFIER:
            return True

        return False

    def parse_declaration_stmt(self) -> VarDeclStmt:
        "parse a variable declaration statement with a semicolon"
        stmt = self.parse_declaration_no_semi()

        if not self.match(";"):
            raise error(self.peek().position, "expected ';' after declaration")

        return stmt

    def parse_declaration_no_semi(self) -> VarDeclStmt:
        """parse a variable declaration without consuming a semicolon, eg. in a "for" statement"""
        start = self.peek().position
        declared_type = self.parse_decl_type()
        name = self.expect_identifier().lexeme

        initializer = None
        if self.match("="):
            initializer = self.parse_expression()

        return VarDeclStmt(start, declared_type, name, initializer)

    def parse_assignment_or_expr_stmt(self) -> Statement:
        "parse an assignment or method-call expression statement"
        start = self.peek().position
        expr = self.parse_expression()

        if self.match("="):
            value = self.parse_expression()
            self.expect(";", "expected ';' after assignment")
            return AssignmentStmt(start, expr, value)

        self.expect(";", "expected ';' after expression statement")

        if not isinstance(expr, CallExpr):
            raise error(start, "expected assignment or method call statement")

        return ExprStmt(start, expr)

    def parse_if(self) -> IfStmt:
        "parse an if statement with an optional else branch"
        start = self.expect("if").position

        self.expect("(")
        condition = self.parse_expression()
        self.expect(")")

        then_branch = self.parse_statement()

        else_branch = None
        if self.match("else"):
            else_branch = self.parse_statement()

        return IfStmt(start, condition, then_branch, else_branch)

    def parse_switch(self) -> SwitchStmt:
        "parse a switch statement"
        start = self.expect("switch").position

        self.expect("(")
        expression = self.parse_expression()
        self.expect(")")

        self.expect("{")
        sections: list[SwitchSection] = []

        while not self.check("}"):
            if self.peek().type == TokenType.EOF:
                raise error(self.peek().position, "expected '}' before end of file")

            label = self.parse_switch_label()
            statements: list[Statement] = []

            while (
                not self.check("case")
                and not self.check("default")
                and not self.check("}")
            ):
                statements.append(self.parse_statement())

            sections.append(SwitchSection(label, statements))

        self.expect("}")
        return SwitchStmt(start, expression, sections)

    def parse_switch_label(self) -> SwitchLabel:
        "parse a case or default switch label"
        tok = self.peek()

        if tok.lexeme == "case":
            start = self.advance().position
            value = self.parse_literal()
            self.expect(":")
            return SwitchLabel(SwitchLabelKind.CASE, value, start)

        if tok.lexeme == "default":
            start = self.advance().position
            self.expect(":")
            return SwitchLabel(SwitchLabelKind.DEFAULT, None, start)

        raise error(tok.position, "expected 'case' or 'default' in switch")

    def parse_while(self) -> WhileStmt:
        "parse a while loop"
        start = self.expect("while").position

        self.expect("(")
        condition = self.parse_expression()
        self.expect(")")

        body = self.parse_statement()

        return WhileStmt(start, condition, body)

    def parse_for(self) -> ForStmt:
        "parse a for loop"
        start = self.expect("for").position

        self.expect("(")

        initializer: Statement | None = None
        if not self.check(";"):
            if self._starts_declaration():
                initializer = self.parse_declaration_no_semi()
            else:
                initializer = self.parse_assignment_no_semi()

        self.expect(";")

        condition = None
        if not self.check(";"):
            condition = self.parse_expression()

        self.expect(";")

        update = None
        if not self.check(")"):
            update = self.parse_assignment_no_semi()

        self.expect(")")

        body = self.parse_statement()

        return ForStmt(start, initializer, condition, update, body)

    def parse_assignment_no_semi(self) -> AssignmentStmt:
        "parse an assignment without consuming a semicolon"
        start = self.peek().position
        target = self.parse_lvalue()

        self.expect("=", "expected '=' in assignment")

        value = self.parse_expression()

        return AssignmentStmt(start, target, value)

    def parse_lvalue(self):
        "parse an assignable name or member access"
        start_tok = self.expect_identifier()
        expr = NameExpr(start_tok.position, start_tok.lexeme)

        while self.match("."):
            member = self.expect_identifier().lexeme
            expr = MemberAccessExpr(expr.position, expr, member)

        return expr

    def parse_foreach(self) -> ForeachStmt:
        "parse a foreach loop"
        start = self.expect("foreach").position

        self.expect("(")
        item_type = self.parse_foreach_type()
        item_name = self.expect_identifier().lexeme
        self.expect("in")
        collection = self.parse_expression()
        self.expect(")")

        body = self.parse_statement()

        return ForeachStmt(start, item_type, item_name, collection, body)

    def parse_try_catch(self) -> TryCatchStmt:
        "parse a try-catch statement"
        start = self.expect("try").position

        try_block = self.parse_block()

        self.expect("catch")
        self.expect("(")
        self.expect("Exception")
        exception_name = self.expect_identifier().lexeme
        self.expect(")")

        catch_block = self.parse_block()

        return TryCatchStmt(start, try_block, exception_name, catch_block)

    def parse_return(self) -> ReturnStmt:
        "parse a return statement"
        start = self.expect("return").position

        value = None
        if not self.check(";"):
            value = self.parse_expression()

        self.expect(";", "expected ';' after return")

        return ReturnStmt(start, value)

    # ------------------------------------------------------------------
    # Grammar: expressions with precedence
    # ------------------------------------------------------------------
    def parse_expression(self):
        "parse an expression using the lowest precedence entry point"
        return self.parse_logical_or()

    def parse_logical_or(self):
        "parse logical OR expressions"
        expr = self.parse_logical_and()

        while self.match("||"):
            operator = "||"
            right = self.parse_logical_and()
            expr = BinaryExpr(expr.position, expr, operator, right)

        return expr

    def parse_logical_and(self):
        "parse logical AND expressions"
        expr = self.parse_equality()

        while self.match("&&"):
            operator = "&&"
            right = self.parse_equality()
            expr = BinaryExpr(expr.position, expr, operator, right)

        return expr

    def parse_equality(self):
        "parse equality and inequality expressions"
        expr = self.parse_relational()

        while self.peek().lexeme in {"==", "!="}:
            operator = self.advance().lexeme
            right = self.parse_relational()
            expr = BinaryExpr(expr.position, expr, operator, right)

        return expr

    def parse_relational(self):
        "parse relational comparison expressions"
        expr = self.parse_additive()

        while self.peek().lexeme in {"<", "<=", ">", ">="}:
            operator = self.advance().lexeme
            right = self.parse_additive()
            expr = BinaryExpr(expr.position, expr, operator, right)

        return expr

    def parse_additive(self):
        "parse addition and subtraction expressions"
        expr = self.parse_multiplicative()

        while self.peek().lexeme in {"+", "-"}:
            operator = self.advance().lexeme
            right = self.parse_multiplicative()
            expr = BinaryExpr(expr.position, expr, operator, right)

        return expr

    def parse_multiplicative(self):
        "parse multiplication, division, and modulo expressions"
        expr = self.parse_unary()

        while self.peek().lexeme in {"*", "/", "%"}:
            operator = self.advance().lexeme
            right = self.parse_unary()
            expr = BinaryExpr(expr.position, expr, operator, right)

        return expr

    def parse_unary(self):
        "parse unary prefix expressions"
        if self.peek().lexeme in {"!", "-"}:
            tok = self.advance()
            operand = self.parse_unary()
            return UnaryExpr(tok.position, tok.lexeme, operand)

        return self.parse_primary()

    def parse_primary(self):
        "parse a primary expression"
        tok = self.peek()

        if tok.lexeme == "new":
            return self.parse_new_expr()

        if tok.lexeme == "(":
            self.advance()
            expr = self.parse_expression()
            self.expect(")")
            return expr

        if tok.type in {TokenType.NUMBER, TokenType.STRING} or tok.lexeme in {
            "true",
            "false",
            "null",
        }:
            return self.parse_literal()

        if tok.type == TokenType.IDENTIFIER:
            return self.parse_postfix_expr()

        raise error(tok.position, "expected expression")

    def parse_literal(self) -> LiteralExpr:
        "parse a literal expression"
        tok = self.peek()

        if tok.type == TokenType.NUMBER:
            self.advance()
            kind = (
                LiteralKind.DOUBLE
                if isinstance(tok.literal_value, float)
                else LiteralKind.INT
            )
            return LiteralExpr(tok.position, tok.lexeme, tok.literal_value, kind)

        if tok.type == TokenType.STRING:
            self.advance()
            return LiteralExpr(
                tok.position,
                tok.lexeme,
                tok.literal_value,
                LiteralKind.STRING,
            )

        if tok.lexeme == "true" or tok.lexeme == "false":
            self.advance()
            return LiteralExpr(
                tok.position,
                tok.lexeme,
                tok.lexeme == "true",
                LiteralKind.BOOL,
            )

        if tok.lexeme == "null":
            self.advance()
            return LiteralExpr(
                tok.position,
                tok.lexeme,
                None,
                LiteralKind.NULL,
            )

        raise error(tok.position, "expected literal")

    def parse_postfix_expr(self):
        "parse names, member access, and calls"
        tok = self.expect_identifier()
        expr = NameExpr(tok.position, tok.lexeme)

        while True:
            if self.match("."):
                member = self.expect_identifier().lexeme
                expr = MemberAccessExpr(expr.position, expr, member)

            elif self.match("("):
                args = []

                if not self.check(")"):
                    args.append(self.parse_expression())
                    while self.match(","):
                        args.append(self.parse_expression())

                self.expect(")")
                expr = CallExpr(expr.position, expr, args)

            else:
                break

        return expr

    def parse_new_expr(self) -> NewExpr:
        "parse an object creation expression"
        start = self.expect("new").position
        typ = self.parse_normal_type()

        self.expect("(")

        args = []
        if not self.check(")"):
            args.append(self.parse_expression())
            while self.match(","):
                args.append(self.parse_expression())

        self.expect(")")

        return NewExpr(start, typ, args)
