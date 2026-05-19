from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SourcePosition:
    """A precise source-code location used in diagnostics."""

    file: str
    line: int = 1
    column: int = 1

    def __str__(self) -> str:
        return f"{self.file}:{self.line}:{self.column}"


@dataclass(frozen=True)
class Diagnostic:
    """Uniform diagnostic message."""

    severity: str
    message: str
    position: SourcePosition

    def __str__(self) -> str:
        return f"{self.position}: {self.severity}: {self.message}"


class DiagnosticError(Exception):
    """Exception wrapper used to stop translation of one invalid source file."""

    def __init__(self, diagnostic: Diagnostic):
        super().__init__(str(diagnostic))
        self.diagnostic = diagnostic


def error(position: SourcePosition, message: str) -> DiagnosticError:
    return DiagnosticError(Diagnostic("error", message, position))
