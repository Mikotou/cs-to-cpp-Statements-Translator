from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Any

from diagnostics import SourcePosition


class TokenType(Enum):
    IDENTIFIER = auto()
    NUMBER = auto()
    STRING = auto()
    KEYWORD = auto()
    OPERATOR = auto()
    DELIMITER = auto()
    EOF = auto()


@dataclass(frozen=True)
class Token:
    type: TokenType
    lexeme: str
    literal_value: Any
    position: SourcePosition

    def matches(self, lexeme: str) -> bool:
        """ token func; check token.lexeme == lexme"""
        return self.lexeme == lexeme

    def __str__(self) -> str:
        return f"{self.type.name}({self.lexeme!r}) at {self.position}"
