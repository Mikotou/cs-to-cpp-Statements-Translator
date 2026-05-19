[中文文档](./README_CN.md) | English
# ECOTE C# to C++ Statements Translator

This project implements a manual translator from a small, method-level subset of
C# into C++ source code for the ECOTE laboratory task.

The translator is intentionally not a full C# compiler. It reads one or more
standalone method declarations, builds a small AST, performs limited semantic
analysis needed by the emitter, and writes one `.cpp` file per valid input file.

## Run

```bash
python main.py -o outputs inputs/positive/Ptc01.cs
python main.py --output outputs inputs/positive/Ptc01.cs inputs/positive/Ptc02.cs
```

`-o` and `--output` point to an existing output directory. The directory is not
created automatically.

For every valid input `.cs` file, the program writes a `.cpp` file with the same
base name into the output directory. For example, `Ptc01.cs` becomes `Ptc01.cpp`.
If the output directory does not exist, the input file cannot be opened, or the
translator finds a lexical, syntax, semantic, or file-handling error, it prints a
diagnostic and skips output generation for that file.

## Translation Pipeline

The code is organized as a simple compiler pipeline:

1. `file_loader.py` opens the UTF-8 input file through a lazy character stream.
2. `lexer.py` converts characters into tokens and skips whitespace/comments.
3. `parser.py` builds AST nodes for the supported method-level language.
4. `semantic_analyser.py` resolves simple local types, `var`, and `foreach`.
5. `emitter.py` formats the analysed AST as C++ source code.
6. `file_saver.py` writes the generated `.cpp` file.

## Supported Subset

### Source Shape

Supported:

- One or more top-level method declarations per input file.
- Optional method modifiers: `public`, `private`, `protected`.
- Method return types: `void` or any supported non-void type.
- Method parameters with explicit non-void types.
- Nested statement blocks with lexical variable scopes.

Not supported:

- Complete C# files with `namespace`, `class`, or `using` declarations.
- Fields, properties, constructors, destructors, events, attributes, interfaces,
  enums, records, structs, or top-level statements.
- `static`, `async`, `override`, `virtual`, `internal`, `sealed`, and other C#
  modifiers.

Access modifiers are accepted in input method declarations but are not emitted in
the C++ output.

### Types

Supported:

- Primitive types: `bool`, `int`, `double`, `string`, `void`.
- User-defined type names such as `SomeClass`.
- Nested `List<T>` types, translated to `std::vector<T>`.
- `var` in local variable declarations and `foreach` item declarations.
- Constructor-style object creation with `new Type(...)`.

Important limits:

- `var` declarations must have an initializer.
- `var` is not accepted in method parameters or method return types.
- The semantic analyser infers only the simple types needed by this project. It
  does not implement a complete C# type checker.

Type mappings:

```text
C# string   -> C++ std::string
C# bool     -> C++ bool
C# int      -> C++ int
C# double   -> C++ double
C# void     -> C++ void
C# var      -> inferred C++ type, or auto in foreach
C# List<T>  -> C++ std::vector<T>
```

The generated C++ code uses `std::string`, `std::vector`, `std::cout`,
`std::endl`, and `std::exception`, but it does not automatically emit `#include`
directives.

### Statements

Supported:

- Local variable declarations, with or without initializers.
- Assignments.
- Method-call expression statements.
- `return;` and `return expression;`.
- `break;`.
- Nested `{ ... }` blocks.
- `if (...) statement` and `if (...) statement else statement`.
- `switch (...) { case literal: ... default: ... }`.
- `while (...) statement`.
- `for (initializer; condition; update) statement`.
- `foreach (type name in collection) statement`.
- `try { ... } catch (Exception e) { ... }`.

Statement limits:

- A statement-level expression without assignment must be a method call.
- `for` initializers may be one declaration or one assignment.
- `for` updates may be one assignment only.
- `foreach` requires the collection expression to have a known `List<T>` type.
- `catch` supports only `catch(Exception name)`.
- `switch` labels are parsed as literals and emitted as C++ `case` labels; for
  compilable C++ output, use C++-valid case constants.

Not supported:

- `do while`, `continue`, `throw`, `goto`, `lock`, `checked`, `unchecked`,
  `yield`, `await`, or `using` statements.
- Multiple variable declarators in one declaration, such as `int a = 1, b = 2;`.
- Compound assignments such as `+=`, `-=`, `*=`, `/=`.
- Increment/decrement operators such as `i++` or `--i`.
- Multiple `catch` clauses, typed catches other than `Exception`, catch filters,
  or `finally`.

### Expressions

Supported:

- Integer and decimal numeric literals.
- String literals with backslash escapes.
- Boolean literals: `true`, `false`.
- `null`.
- Identifier references.
- Member access with `.`, such as `obj.value` or `e.Message`.
- Method calls with zero or more comma-separated arguments.
- Constructor calls: `new Type(...)`.
- Parenthesized expressions.
- Unary `!` and unary `-`.
- Binary arithmetic: `+`, `-`, `*`, `/`, `%`.
- Relational operators: `<`, `<=`, `>`, `>=`.
- Equality operators: `==`, `!=`.
- Logical operators: `&&`, `||`.

Expression limits:

- Operator precedence is implemented for logical, equality, relational,
  additive, multiplicative, and unary expressions.
- Method calls may be chained through member access, such as `obj.do_action(x)`.
- The analyser does not reject every invalid C# expression. For example, it does
  not fully check method existence, return type compatibility, or assignment type
  compatibility.

Not supported:

- Lambdas (`=>`) and LINQ-style expressions.
- Indexing (`a[i]`), arrays, array initializers, and collection initializers.
- Object initializers such as `new Person { Name = "Ada" }`.
- String interpolation, verbatim strings, character literals, decimal suffixes,
  float suffixes, hexadecimal numbers, or scientific notation.
- Casts, `is`, `as`, `typeof`, `sizeof`, ternary `?:`, null-coalescing `??`,
  null-conditional `?.`, bitwise operators, and shift operators.

### Built-In Rewrites

The emitter applies these C#-to-C++ rewrites:

```text
Console.WriteLine(x)       -> std::cout << x << std::endl
list.Add(x)                -> list.push_back(x)
e.Message                  -> e.what()
List<T> name = new List<T>() -> std::vector<T> name
Type obj = new Type(args)  -> Type obj(args)
```

Unknown method calls and user-defined type names are preserved in the generated
C++ as far as the supported syntax allows.

## Diagnostics

Diagnostics include the file name, line, column, severity, and message:

```text
inputs/negative/Ntc06.cs:4:5: error: cannot infer type for var without initializer
```

The translator reports errors for cases such as:

- Unsupported `class`, `namespace`, or `using` constructs.
- Lambda syntax using `=>`.
- Unterminated string literals.
- Unterminated block comments.
- Malformed number literals.
- Missing braces, semicolons, or required syntax.
- `var` declarations without initializers.
- `foreach` over a known non-list value.

## Input Language Grammar (EBNF)

This grammar describes the accepted method-level input language implemented by
`parser.py`. Whitespace, line comments (`// ...`), and block comments
(`/* ... */`) may appear between tokens and are ignored by the lexer.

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

Reserved keywords cannot be used where the parser expects an `identifier`.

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
