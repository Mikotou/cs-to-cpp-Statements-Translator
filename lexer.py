from __future__ import annotations

from diagnostics import error
from file_loader import LazyCharStream
from tokens import Token, TokenType


KEYWORDS = {
    "public", "private", "protected",
    "bool", "int", "double", "string", "void", "var", "List",
    "if", "else", "switch", "case", "default", "while", "for", "foreach", "in",
    "try", "catch", "Exception", "return", "break", "new",
    "true", "false", "null",
}

TWO_CHAR_OPERATORS = {"==", "!=", "<=", ">=", "&&", "||", "=>"}
ONE_CHAR_OPERATORS = {"+", "-", "*", "/", "%", "=", "<", ">", "!"}
DELIMITERS = {"(", ")", "{", "}", "[", "]", ";", ",", ":", "."}


class Lexer:
    """Manual lexical analyser: characters -> tokens."""

    def __init__(self, stream: LazyCharStream):
        """Keep the source character stream that tokenization reads from."""
        self.stream = stream

    def next_token(self) -> Token:
        """Read and classify the next token from the input stream."""
        self._skip_whitespace_and_comments()
        pos = self.stream.position
        ch = self.stream.peek()

        if ch == "":
            return Token(TokenType.EOF, "<EOF>", None, pos)
        if ch.isalpha() or ch == "_":
            return self._identifier_or_keyword()
        if ch.isdigit():
            return self._number()
        if ch == '"':
            return self._string()

        two = ch + self.stream.peek(1)
        if two in TWO_CHAR_OPERATORS:
            self.stream.advance()
            self.stream.advance()
            if two == "=>":
                raise error(pos, "unsupported construct: lambda expression")
            return Token(TokenType.OPERATOR, two, None, pos)

        if ch in ONE_CHAR_OPERATORS:
            self.stream.advance()
            return Token(TokenType.OPERATOR, ch, None, pos)

        if ch in DELIMITERS:
            self.stream.advance()
            return Token(TokenType.DELIMITER, ch, None, pos)

        raise error(pos, f"unexpected character {ch!r}")

    def _skip_whitespace_and_comments(self) -> None:
        """Advance past trivia so the next token starts on meaningful text."""
        while True:
            ch = self.stream.peek()
            if ch != "" and ch.isspace():
                self.stream.advance()
                continue

            if ch == "/" and self.stream.peek(1) == "/":
                while self.stream.peek() not in {"", "\n"}:
                    self.stream.advance()
                continue

            if ch == "/" and self.stream.peek(1) == "*":
                start = self.stream.position
                self.stream.advance()
                self.stream.advance()
                while True:
                    if self.stream.peek() == "":
                        raise error(start, "unterminated block comment")
                    if self.stream.peek() == "*" and self.stream.peek(1) == "/":
                        self.stream.advance()
                        self.stream.advance()
                        break
                    self.stream.advance()
                continue

            break

    def _identifier_or_keyword(self) -> Token:
        """Collect an identifier and mark it as a keyword when applicable."""
        pos = self.stream.position
        chars: list[str] = []
        while True:
            ch = self.stream.peek()
            if ch.isalnum() or ch == "_":
                chars.append(self.stream.advance())
            else:
                break
        text = "".join(chars)
        token_type = TokenType.KEYWORD if text in KEYWORDS else TokenType.IDENTIFIER
        return Token(token_type, text, text, pos)

    def _number(self) -> Token:
        """Collect an integer or floating-point numeric literal token."""
        pos = self.stream.position
        chars: list[str] = []

        # Integer part.
        while self.stream.peek().isdigit():
            chars.append(self.stream.advance())

        # Optional decimal part.
        if self.stream.peek() == ".":

            if self.stream.peek(1) == ".":
                raise error(pos, "malformed number literal")

            if not self.stream.peek(1).isdigit():
                raise error(pos, "malformed number literal")

            chars.append(self.stream.advance())  # consume "."
            while self.stream.peek().isdigit():
                chars.append(self.stream.advance())

            # Reject 123.45.6
            if self.stream.peek() == ".":
                raise error(pos, "malformed number literal")

        if self.stream.peek().isalpha() or self.stream.peek() == "_":
            raise error(pos, "malformed number literal")

        text = "".join(chars)
        value = float(text) if "." in text else int(text)
        return Token(TokenType.NUMBER, text, value, pos)

    def _string(self) -> Token:
        """Collect a quoted string literal and detect unterminated strings."""
        pos = self.stream.position
        chars = [self.stream.advance()]  # opening quote
        value_chars: list[str] = []
        while True:
            ch = self.stream.peek()
            if ch == "":
                raise error(pos, "unterminated string literal")
            if ch == "\n":
                raise error(pos, "unterminated string literal")
            if ch == '"':
                chars.append(self.stream.advance())
                break
            if ch == "\\":
                chars.append(self.stream.advance())
                esc = self.stream.peek()
                if esc == "":
                    raise error(pos, "unterminated string literal")
                chars.append(self.stream.advance())
                value_chars.append("\\" + esc)
            else:
                c = self.stream.advance()
                chars.append(c)
                value_chars.append(c)
        return Token(TokenType.STRING, "".join(chars), "".join(value_chars), pos)
