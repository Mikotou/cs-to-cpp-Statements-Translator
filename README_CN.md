中文 | [English](./README.md)
# ECOTE C# to C++ Statements Translator 中文说明

本项目实现了一个手写的 C# 子集到 C++ 的 translator，用于 ECOTE laboratory task。

它不是一个完整的 C# compiler，而是面向 method-level 的小型翻译器。程序读取一个或多个独立的方法声明，构建简单 AST，执行翻译所需的有限 semantic analysis，然后为每个合法的输入文件生成一个 `.cpp` 文件。

## 运行方式

```bash
python main.py -o outputs inputs/positive/Ptc01.cs
python main.py --output outputs inputs/positive/Ptc01.cs inputs/positive/Ptc02.cs
```

`-o` 和 `--output` 都表示输出目录。这个目录必须已经存在，程序不会自动创建。

对于每一个合法的 `.cs` 输入文件，程序会在输出目录中生成同名 `.cpp` 文件。例如，`Ptc01.cs` 会生成 `Ptc01.cpp`。如果输出目录不存在、输入文件无法打开，或者 translator 检测到 lexical、syntax、semantic 或 file-handling error，程序会输出 diagnostic，并跳过该文件的输出生成。

## Translation Pipeline

项目代码按照一个简单的 compiler pipeline 组织：

1. `file_loader.py` 使用 lazy character stream 打开 UTF-8 输入文件。
2. `lexer.py` 将字符转换为 tokens，并跳过 whitespace 和 comments。
3. `parser.py` 根据支持的 method-level language 构建 AST nodes。
4. `semantic_analyser.py` 解析简单 local types，并处理 `var` 和 `foreach`。
5. `emitter.py` 将分析后的 AST 格式化为 C++ source code。
6. `file_saver.py` 写入生成的 `.cpp` 文件。

## Supported Subset

### Source Shape

支持：

- 每个输入文件中包含一个或多个 top-level method declarations。
- 可选的方法修饰符：`public`、`private`、`protected`。
- 方法返回类型可以是 `void` 或支持的 non-void type。
- 方法参数必须使用显式 non-void type。
- 支持嵌套 statement blocks，并带有 lexical variable scopes。

不支持：

- 完整 C# 文件结构，例如 `namespace`、`class`、`using` declarations。
- Fields、properties、constructors、destructors、events、attributes、interfaces、enums、records、structs 或 top-level statements。
- `static`、`async`、`override`、`virtual`、`internal`、`sealed` 以及其他 C# modifiers。

输入方法声明中的 access modifiers 可以被 parser 接受，但不会出现在生成的 C++ 代码中。

### Types

支持：

- Primitive types：`bool`、`int`、`double`、`string`、`void`。
- User-defined type names，例如 `SomeClass`。
- 嵌套的 `List<T>` 类型，会翻译为 `std::vector<T>`。
- `var` 可用于 local variable declarations 和 `foreach` item declarations。
- 使用 `new Type(...)` 的 constructor-style object creation。

重要限制：

- `var` declaration 必须带 initializer。
- `var` 不能用于 method parameters 或 method return types。
- `semantic_analyser.py` 只推断本项目翻译所需的简单类型，不实现完整 C# type checker。

类型映射：

```text
C# string   -> C++ std::string
C# bool     -> C++ bool
C# int      -> C++ int
C# double   -> C++ double
C# void     -> C++ void
C# var      -> inferred C++ type, or auto in foreach
C# List<T>  -> C++ std::vector<T>
```

生成的 C++ 代码会使用 `std::string`、`std::vector`、`std::cout`、`std::endl` 和 `std::exception`，但不会自动生成 `#include` directives。

### Statements

支持：

- Local variable declarations，可以有 initializer，也可以没有。
- Assignments。
- Method-call expression statements。
- `return;` 和 `return expression;`。
- `break;`。
- 嵌套 `{ ... }` blocks。
- `if (...) statement` 和 `if (...) statement else statement`。
- `switch (...) { case literal: ... default: ... }`。
- `while (...) statement`。
- `for (initializer; condition; update) statement`。
- `foreach (type name in collection) statement`。
- `try { ... } catch (Exception e) { ... }`。

语句限制：

- 如果一个 statement-level expression 不是 assignment，那么它必须是 method call。
- `for` initializer 只能是一个 declaration 或一个 assignment。
- `for` update 只能是一个 assignment。
- `foreach` 要求 collection expression 具有已知的 `List<T>` 类型。
- `catch` 只支持 `catch(Exception name)`。
- `switch` labels 会按 literals 解析并输出为 C++ `case` labels；如果希望生成的 C++ 可编译，应使用 C++ 合法的 case constants。

不支持：

- `do while`、`continue`、`throw`、`goto`、`lock`、`checked`、`unchecked`、`yield`、`await` 或 `using` statements。
- 一个 declaration 中声明多个变量，例如 `int a = 1, b = 2;`。
- Compound assignments，例如 `+=`、`-=`、`*=`、`/=`。
- Increment/decrement operators，例如 `i++` 或 `--i`。
- 多个 `catch` clauses、除 `Exception` 外的 typed catches、catch filters 或 `finally`。

### Expressions

支持：

- Integer 和 decimal numeric literals。
- 带 backslash escapes 的 string literals。
- Boolean literals：`true`、`false`。
- `null`。
- Identifier references。
- 使用 `.` 的 member access，例如 `obj.value` 或 `e.Message`。
- 带零个或多个参数的 method calls。
- Constructor calls：`new Type(...)`。
- Parenthesized expressions。
- Unary `!` 和 unary `-`。
- Binary arithmetic：`+`、`-`、`*`、`/`、`%`。
- Relational operators：`<`、`<=`、`>`、`>=`。
- Equality operators：`==`、`!=`。
- Logical operators：`&&`、`||`。

表达式限制：

- 已实现 logical、equality、relational、additive、multiplicative 和 unary expressions 的 operator precedence。
- Method calls 可以通过 member access 链式调用，例如 `obj.do_action(x)`。
- analyser 不会拒绝每一种非法 C# expression。例如，它不会完整检查 method 是否存在、return type 是否匹配，或 assignment type 是否兼容。

不支持：

- Lambdas (`=>`) 和 LINQ-style expressions。
- Indexing (`a[i]`)、arrays、array initializers 和 collection initializers。
- Object initializers，例如 `new Person { Name = "Ada" }`。
- String interpolation、verbatim strings、character literals、decimal suffixes、float suffixes、hexadecimal numbers 或 scientific notation。
- Casts、`is`、`as`、`typeof`、`sizeof`、ternary `?:`、null-coalescing `??`、null-conditional `?.`、bitwise operators 和 shift operators。

### Built-In Rewrites

`emitter.py` 会执行以下 C# 到 C++ 的内置重写：

```text
Console.WriteLine(x)         -> std::cout << x << std::endl
list.Add(x)                  -> list.push_back(x)
e.Message                    -> e.what()
List<T> name = new List<T>() -> std::vector<T> name
Type obj = new Type(args)    -> Type obj(args)
```

未知 method calls 和 user-defined type names 会在支持语法允许的范围内尽量保留到生成的 C++ 中。

## Diagnostics

Diagnostic 包含文件名、行号、列号、severity 和 message：

```text
inputs/negative/Ntc06.cs:4:5: error: cannot infer type for var without initializer
```

translator 会对以下情况报告错误：

- 不支持的 `class`、`namespace` 或 `using` constructs。
- 使用 `=>` 的 lambda syntax。
- 未结束的 string literals。
- 未结束的 block comments。
- 格式错误的 number literals。
- 缺少 braces、semicolons 或其他必需语法。
- 没有 initializer 的 `var` declarations。
- 对已知 non-list value 使用 `foreach`。

## Input Language Grammar (Extended Backus-Naur Form, EBNF)

下面的 grammar 描述了 `parser.py` 实际接受的 method-level input language。Whitespace、line comments (`// ...`) 和 block comments (`/* ... */`) 可以出现在 tokens 之间，并会被 lexer 忽略。

```ebnf
program              = method_decl , { method_decl } ;

method_decl          = [ modifier ] , return_type , identifier ,
                       "(" , [ parameter_list ] , ")" , block ;
modifier             = "public" | "private" | "protected" ;
parameter_list       = parameter , { "," , parameter } ;
parameter            = normal_type , identifier ;
return_type          = "void" | normal_type ;

normal_type          = builtin_type | list_type | identifier ;
builtin_type         = "bool" | "int" | "double" | "string" ;
list_type            = "List" , "<" , normal_type , ">" ;
decl_type            = "var" | normal_type ;
foreach_type         = "var" | normal_type ;

block                = "{" , { statement } , "}" ;

statement            = block
                     | if_stmt
                     | switch_stmt
                     | while_stmt
                     | for_stmt
                     | foreach_stmt
                     | try_catch_stmt
                     | return_stmt
                     | break_stmt
                     | declaration_stmt
                     | assignment_stmt
                     | call_stmt ;

declaration_stmt     = declaration_no_semi , ";" ;
declaration_no_semi  = decl_type , identifier , [ "=" , expression ] ;

assignment_stmt      = expression , "=" , expression , ";" ;
call_stmt            = call_expr , ";" ;

if_stmt              = "if" , "(" , expression , ")" , statement ,
                       [ "else" , statement ] ;

switch_stmt          = "switch" , "(" , expression , ")" ,
                       "{" , { switch_section } , "}" ;
switch_section       = switch_label , { statement } ;
switch_label         = "case" , literal , ":" | "default" , ":" ;

while_stmt           = "while" , "(" , expression , ")" , statement ;

for_stmt             = "for" , "(" ,
                       [ for_initializer ] , ";" ,
                       [ expression ] , ";" ,
                       [ assignment_no_semi ] , ")" ,
                       statement ;
for_initializer      = declaration_no_semi | assignment_no_semi ;
assignment_no_semi   = lvalue , "=" , expression ;
lvalue               = identifier , { "." , identifier } ;

foreach_stmt         = "foreach" , "(" , foreach_type , identifier ,
                       "in" , expression , ")" , statement ;

try_catch_stmt       = "try" , block ,
                       "catch" , "(" , "Exception" , identifier , ")" ,
                       block ;

return_stmt          = "return" , [ expression ] , ";" ;
break_stmt           = "break" , ";" ;

expression           = logical_or ;
logical_or           = logical_and , { "||" , logical_and } ;
logical_and          = equality , { "&&" , equality } ;
equality             = relational , { ( "==" | "!=" ) , relational } ;
relational           = additive ,
                       { ( "<" | "<=" | ">" | ">=" ) , additive } ;
additive             = multiplicative ,
                       { ( "+" | "-" ) , multiplicative } ;
multiplicative       = unary ,
                       { ( "*" | "/" | "%" ) , unary } ;
unary                = ( "!" | "-" ) , unary | primary ;

primary              = literal
                     | postfix_expr
                     | new_expr
                     | "(" , expression , ")" ;

postfix_expr         = identifier , { "." , identifier | call_suffix } ;
call_expr            = identifier , { "." , identifier } ,
                       call_suffix ,
                       { "." , identifier | call_suffix } ;
call_suffix          = "(" , [ argument_list ] , ")" ;
argument_list        = expression , { "," , expression } ;

new_expr             = "new" , normal_type ,
                       "(" , [ argument_list ] , ")" ;

literal              = int_literal
                     | double_literal
                     | string_literal
                     | "true"
                     | "false"
                     | "null" ;

identifier           = identifier_start , { identifier_part } ;
identifier_start     = "A".."Z" | "a".."z" | "_" ;
identifier_part      = identifier_start | "0".."9" ;

int_literal          = digit , { digit } ;
double_literal       = digit , { digit } , "." , digit , { digit } ;
string_literal       = quote , { string_char | escape_sequence } , quote ;
quote                = '"' ;
escape_sequence      = backslash , escaped_char ;
backslash            = "\\" ;
string_char          = ? any character except quote, backslash, or newline ? ;
escaped_char         = ? any character ? ;

digit                = "0".."9" ;
```

Reserved keywords 不能在 parser 期望 `identifier` 的位置使用。

## File Structure

```text
main.py                  CLI entry point
cli.py                   Argument parsing and per-file orchestration
pipeline.py              Translation pipeline
file_loader.py           UTF-8 input loading and lazy character stream
lexer.py                 Manual lexer
tokens.py                Token definitions
parser.py                Recursive-descent parser
ast_nodes.py             AST dataclasses
typesys.py               Internal type representation and C++ type mapping
semantic_analyser.py     Limited semantic analysis and type inference
emitter.py               C++ source emitter
file_saver.py            Output file writer
diagnostics.py           Diagnostic data structures and errors
inputs/positive/         Accepted example inputs
inputs/negative/         Rejected example inputs
outputs/                 Example generated C++ outputs
```
