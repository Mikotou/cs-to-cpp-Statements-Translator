from __future__ import annotations

import argparse
import sys

from diagnostics import DiagnosticError
from file_saver import FileSaver
from pipeline import TranslationPipeline


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("input_files", nargs="+", help="One or more input .cs files")
    output = parser.add_mutually_exclusive_group(required=True)
    output.add_argument(
        "-o",
        "--output",
        help="Existing output directory for generated .cpp files",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    output_dir = args.output or args.out_dir
    saver = FileSaver(output_dir)
    if not saver.output_dir_exists():
        print(f"{output_dir}: error: output path does not exist or is not a directory", file=sys.stderr)
        return 1

    pipeline = TranslationPipeline()
    failed = False

    for input_path in args.input_files:
        try:
            cpp_text = pipeline.translate_file(input_path)
            output_path = saver.save(input_path, cpp_text)
            print(f"{input_path} -> {output_path}")
        except DiagnosticError as exc:
            failed = True
            print(exc.diagnostic, file=sys.stderr)
        except Exception as exc:  # defensive: keep one bad file from hiding other files
            failed = True
            print(f"{input_path}:1:1: error: internal error: {exc}", file=sys.stderr)

    return 1 if failed else 0
