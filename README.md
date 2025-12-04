# Mini C Compiler

A simple compiler for a subset of the C programming language, written in Python. This project demonstrates the basic stages of compilation: lexing, parsing, semantic analysis, intermediate representation (IR) generation, and code generation.

## Features

- Supports integer variables, arithmetic, control flow (`if`, `while`, `return`)
- Generates tokens, builds an abstract syntax tree (AST), and performs semantic checks
- Modular design for easy extension


## Usage

```sh
python main.py input.c output.s
```

- input.c: Source C file to compile
- `output.s`: Output file (e.g., assembly or IR)

## Example

Given input.c:
```c
int main() {
    int x = 10;
    while (x > 0) {
        x = x - 1;
    }
    return x;
}
```

Run:
```sh
python main.py input.c output.s
```