from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from diagnostics import SourcePosition
from typesys import TypeInfo


class SwitchLabelKind(Enum):
    """Example:
        switch (x) {
            case 1:
                break;
            default:
                break;
        }

    Attribute mapping:
        CASE    -> the `case 1:` label
        DEFAULT -> the `default:` label
    """

    CASE = "case"
    DEFAULT = "default"


class LiteralKind(Enum):
    """Example:
        int i = 123;
        double d = 3.14;
        string s = "hello";
        bool ok = true;
        string empty = null;

    Attribute mapping:
        INT    -> `123`
        DOUBLE -> `3.14`
        STRING -> `"hello"`
        BOOL   -> `true`
        NULL   -> `null`
    """

    INT = "int"
    DOUBLE = "double"
    STRING = "string"
    BOOL = "bool"
    NULL = "null"


@dataclass
class Node:
    """Example:
        return x;

    Attribute mapping:
        position -> the source location of this node, usually the first token
                    such as `return`
    """

    position: SourcePosition


@dataclass
class Program(Node):
    """Example:
        int Add(int a, int b) {
            return a + b;
        }

        bool IsPositive(int x) {
            return x > 0;
        }

    Attribute mapping:
        position -> the beginning of the program, usually the first method
        methods  -> [MethodDecl for `Add`, MethodDecl for `IsPositive`]
    """

    methods: list["MethodDecl"] = field(default_factory=list)


@dataclass
class MethodDecl(Node):
    """Example:
        public int Add(int a, int b) {
            return a + b;
        }

    Attribute mapping:
        position    -> `public`
        modifier    -> `public`
        return_type -> `int`
        name        -> `Add`
        params      -> [(int, `a`), (int, `b`)]
        body        -> `{ return a + b; }`
    """

    modifier: Optional[str]
    return_type: TypeInfo
    name: str
    params: list[tuple[TypeInfo, str]]
    body: "BlockStmt"


class Statement(Node):
    """Example:
        return x;

    Attribute mapping:
        position -> the source location of the statement

    Concrete statement attributes are defined by subclasses such as
    ReturnStmt, IfStmt, and AssignmentStmt.
    """

    pass


@dataclass
class BlockStmt(Statement):
    """Example:
        {
            int x = 1;
            x = x + 1;
            return x;
        }

    Attribute mapping:
        position   -> `{`
        statements -> [`int x = 1;`, `x = x + 1;`, `return x;`]
    """

    statements: list[Statement] = field(default_factory=list)


@dataclass
class VarDeclStmt(Statement):
    """Example:
        int count = 0;

    Attribute mapping:
        position      -> `int`
        declared_type -> `int`
        name          -> `count`
        initializer   -> `0`
        inferred_type -> semantic result for the variable, usually `int`
    """

    declared_type: TypeInfo
    name: str
    initializer: Optional["Expression"]
    inferred_type: Optional[TypeInfo] = None


@dataclass
class AssignmentStmt(Statement):
    """Example:
        count = count + 1;

    Attribute mapping:
        position -> `count`
        target   -> `count`
        value    -> `count + 1`
    """

    target: "Expression"
    value: "Expression"


@dataclass
class ExprStmt(Statement):
    """Example:
        Print(count);

    Attribute mapping:
        position   -> `Print`
        expression -> `Print(count)`
    """

    expression: CallExpr


@dataclass
class ReturnStmt(Statement):
    """Example:
        return count;

    Attribute mapping:
        position -> `return`
        value    -> `count`

    For `return;`, value is None.
    """

    value: Optional["Expression"]


@dataclass
class BreakStmt(Statement):
    """Example:
        switch (x) {
            case 1:
                break;
        }

    Attribute mapping:
        position -> `break`
    """

    pass


@dataclass
class IfStmt(Statement):
    """Example:
        if (x > 0) {
            return x;
        } else {
            return -x;
        }

    Attribute mapping:
        position    -> `if`
        condition   -> `x > 0`
        then_branch -> `{ return x; }`
        else_branch -> `{ return -x; }`
    """

    condition: "Expression"
    then_branch: Statement
    else_branch: Optional[Statement]


@dataclass
class WhileStmt(Statement):
    """Example:
        while (i < 10) {
            i = i + 1;
        }

    Attribute mapping:
        position  -> `while`
        condition -> `i < 10`
        body      -> `{ i = i + 1; }`
    """

    condition: "Expression"
    body: Statement


@dataclass
class ForStmt(Statement):
    """Example:
        for (int i = 0; i < 10; i = i + 1) {
            sum = sum + i;
        }

    Attribute mapping:
        position    -> `for`
        initializer -> `int i = 0`
        condition   -> `i < 10`
        update      -> `i = i + 1`
        body        -> `{ sum = sum + i; }`
    """

    initializer: Optional[Statement]
    condition: Optional["Expression"]
    update: Optional[AssignmentStmt]
    body: Statement


@dataclass
class ForeachStmt(Statement):
    """Example:
        foreach (var item in items) {
            Print(item);
        }

    Attribute mapping:
        position           -> `foreach`
        item_type          -> `var`
        item_name          -> `item`
        collection         -> `items`
        body               -> `{ Print(item); }`
        resolved_item_type -> semantic result for each item in `items`
    """

    item_type: TypeInfo
    item_name: str
    collection: "Expression"
    body: Statement
    resolved_item_type: Optional[TypeInfo] = None   #inferred type of items in the collection


@dataclass
class TryCatchStmt(Statement):
    """Example:
        try {
            Work();
        } catch (Exception ex) {
            Handle(ex);
        }

    Attribute mapping:
        position       -> `try`
        try_block      -> `{ Work(); }`
        exception_name -> `ex`
        catch_block    -> `{ Handle(ex); }`
    """

    try_block: BlockStmt
    exception_name: str
    catch_block: BlockStmt


@dataclass
class SwitchLabel:
    """Example:
        case 1:
            result = "one";

    Attribute mapping:
        kind     -> SwitchLabelKind.CASE
        value    -> `1`
        position -> `case`

    For `default:`, kind is DEFAULT and value is None.
    """

    kind: SwitchLabelKind
    value: Optional["LiteralExpr"]
    position: SourcePosition


@dataclass
class SwitchSection:
    """Example:
        case 1:
            result = "one";
            break;

    Attribute mapping:
        label      -> `case 1:`
        statements -> [`result = "one";`, `break;`]
    """

    label: SwitchLabel
    statements: list[Statement]


@dataclass
class SwitchStmt(Statement):
    """Example:
        switch (x) {
            case 1:
                result = "one";
                break;
            default:
                result = "other";
                break;
        }

    Attribute mapping:
        position   -> `switch`
        expression -> `x`
        sections   -> [`case 1: ...`, `default: ...`]
    """

    expression: "Expression"
    sections: list[SwitchSection]


class Expression(Node):
    """Example:
        x + 1

    Attribute mapping:
        position      -> the source location of the expression
        inferred_type -> semantic result, for example `int`

    Concrete expression attributes are defined by subclasses such as
    BinaryExpr, NameExpr, and CallExpr.
    """

    inferred_type: Optional[TypeInfo] = None


@dataclass
class LiteralExpr(Expression):
    """Example:
        42

    Attribute mapping:
        position      -> `42`
        lexeme        -> `"42"`
        value         -> 42
        kind          -> LiteralKind.INT
        inferred_type -> semantic result, usually `int`
    """

    lexeme: str
    value: object
    kind: LiteralKind
    inferred_type: Optional[TypeInfo] = None


@dataclass
class NameExpr(Expression):
    """Example:
        count

    Attribute mapping:
        position      -> `count`
        name          -> `count`
        inferred_type -> semantic result for the referenced name
    """

    name: str
    inferred_type: Optional[TypeInfo] = None


@dataclass
class MemberAccessExpr(Expression):
    """Example:
        person.Name

    Attribute mapping:
        position      -> `person`
        target        -> `person`
        member        -> `Name`
        inferred_type -> semantic result for `person.Name`
    """

    target: Expression
    member: str
    inferred_type: Optional[TypeInfo] = None


@dataclass
class CallExpr(Expression):
    """Example:
        Math.Max(a, b)

    Attribute mapping:
        position      -> `Math`
        callee        -> `Math.Max`
        args          -> [`a`, `b`]
        inferred_type -> semantic result for the call return value
    """

    callee: Expression
    args: list[Expression]
    inferred_type: Optional[TypeInfo] = None


@dataclass
class NewExpr(Expression):
    """Example:
        new Person("Ada")

    Attribute mapping:
        position      -> `new`
        type_info     -> `Person`
        args          -> [`"Ada"`]
        inferred_type -> semantic result, usually `Person`
    """

    type_info: TypeInfo
    args: list[Expression]
    inferred_type: Optional[TypeInfo] = None


@dataclass
class UnaryExpr(Expression):
    """Example:
        !isReady

    Attribute mapping:
        position      -> `!`
        operator      -> `!`
        operand       -> `isReady`
        inferred_type -> semantic result for `!isReady`
    """

    operator: str
    operand: Expression
    inferred_type: Optional[TypeInfo] = None


@dataclass
class BinaryExpr(Expression):
    """Example:
        isReady && hasItems

    Attribute mapping:
        position      -> `isReady`
        left          -> `isReady`
        operator      -> `&&`
        right         -> `hasItems`
        inferred_type -> semantic result for `isReady && hasItems`
    """

    left: Expression
    operator: str
    right: Expression
    inferred_type: Optional[TypeInfo] = None
