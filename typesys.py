from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TypeInfo:
    """Internal representation of supported types."""

    name: str
    args: tuple["TypeInfo", ...] = field(default_factory=tuple)

    #get the simple type's type
    @staticmethod
    def simple(name: str) -> "TypeInfo":
        return TypeInfo(name)

    @staticmethod
    def list_of(inner: "TypeInfo") -> "TypeInfo":
        return TypeInfo("List", (inner,))

    @property
    def is_var(self) -> bool:
        return self.name == "var" and not self.args

    @property
    def is_void(self) -> bool:
        return self.name == "void" and not self.args

    @property
    def is_list(self) -> bool:
        return self.name == "List" and len(self.args) == 1

    def to_cpp(self) -> str:
        if self.name == "string":
            return "std::string"
        if self.name == "bool":
            return "bool"
        if self.name == "int":
            return "int"
        if self.name == "double":
            return "double"
        if self.name == "void":
            return "void"
        if self.name == "var":
            return "auto"
        if self.name == "List" and self.args:
            return f"std::vector<{self.args[0].to_cpp()}>"
        return self.name

    def __str__(self) -> str:
        if self.is_list:
            return f"List<{self.args[0]}>"
        return self.name
