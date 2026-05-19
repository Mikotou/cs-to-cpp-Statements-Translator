from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class FileSaver:
    """Writes generated C++ source files."""

    output_dir: str

    def output_dir_exists(self) -> bool:
        return os.path.isdir(self.output_dir)

    def output_path_for(self, input_path: str) -> str:
        base = os.path.splitext(os.path.basename(input_path))[0]
        return os.path.join(self.output_dir, base + ".cpp")

    def save(self, input_path: str, text: str) -> str:
        out_path = self.output_path_for(input_path)
        with open(out_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return out_path
