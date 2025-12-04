import sys
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.codegen import CodeGenerator
from pprint import pprint

class MiniCCompiler:
    def __init__(self, input_file: str, output_file: str):
        self.input_file = input_file
        self.output_file = output_file

    def compile(self) -> None:
        source = self._load_source()

        # Lexing
        lexer = Lexer(source)
        tokens = lexer.run()
        print("=== TOKENS ===")
        pprint(tokens)
        print()

        # Parsing
        parser = Parser(tokens)
        ast = parser.parse()
        print("=== AST ===")
        pprint(ast)
        print()

        # Semantic Analysis
        print("=== SEMANTIC ANALYSIS ===")
        analyzer = SemanticAnalyzer()
        analyzer.analyze(ast)
        print("Semantic analysis passed!")
        print()

        # IR Generation
        print("=== IR GENERATION ===")
        irgen = IRGenerator()
        instructions = irgen.generate(ast)
        for instr in instructions:
            print(f"  {instr}")
        print()

        # Codegen
        print("=== CODE GENERATION ===")
        codegen = CodeGenerator(instructions)
        output = codegen.generate()
        print(output)
        print()

        # Write file
        with open(self.output_file, "w") as f:
            f.write(output)

        print(f"Compilation success! Output written to {self.output_file}")

    def _load_source(self) -> str:
        with open(self.input_file, "r") as file:
            return file.read()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python main.py <input.c> <output.s>")
        sys.exit(1)

    compiler = MiniCCompiler(sys.argv[1], sys.argv[2])
    compiler.compile()
