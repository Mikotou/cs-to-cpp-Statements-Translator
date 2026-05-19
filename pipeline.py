from __future__ import annotations

from emitter import CppEmitter
from file_loader import FileLoader
from lexer import Lexer
from parser import Parser
from semantic_analyser import SemanticAnalyser


class TranslationPipeline:
    """Coordinates one C# input file through all translation stages."""

    def __init__(self) -> None:
        self.loader = FileLoader()

    def translate_file(self, input_path: str) -> str:
        stream = self.loader.open(input_path)
        try:
            lexer = Lexer(stream)
            parser = Parser(lexer)
            program = parser.parse()
            SemanticAnalyser().analyse(program)
            return CppEmitter().emit(program)
        finally:
            stream.close()
