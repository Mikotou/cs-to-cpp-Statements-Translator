from __future__ import annotations

import os
from dataclasses import dataclass
from typing import TextIO

from diagnostics import SourcePosition, error


class LazyCharStream:
    def __init__(self, path: str, handle: TextIO):
        self.path = path
        self._handle = handle
        self._buffer: list[str] = []
        self._eof = False
        self.line = 1
        self.column = 1

    def _fill(self, count: int) -> None:
        """push characters into the stream buffer"""
        while not self._eof and len(self._buffer) < count:
            ch = self._handle.read(1)
            if ch == "":
                self._eof = True
                break
            self._buffer.append(ch)

    def peek(self, offset: int = 0) -> str:
        """peak current char from the stream"""
        self._fill(offset + 1)
        if offset < len(self._buffer):
            return self._buffer[offset]
        return ""

    def advance(self) -> str:
        """get the current char but consume it, and move forward"""
        self._fill(1)
        if not self._buffer:
            return ""

        ch = self._buffer.pop(0)

        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1

        return ch

    @property
    def position(self) -> SourcePosition:
        return SourcePosition(self.path, self.line, self.column)

    def close(self) -> None:
        self._handle.close()


@dataclass
class FileLoader:
    """Opens input files and provides LazyCharStream instances."""

    def open(self, path: str) -> LazyCharStream:
        if not os.path.exists(path) or not os.path.isfile(path):
            raise error(SourcePosition(path, 1, 1), "cannot open input file")
        try:
            handle = open(path, "r", encoding="utf-8")
        except OSError:
            raise error(SourcePosition(path, 1, 1), "cannot open input file")
        return LazyCharStream(path, handle)
