import sys
import subprocess
import os
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator
from compiler.codegen import CodeGenerator
from pprint import pprint

class MiniCCompiler:
    def __init__(self, input_file: str, output_file: str, assemble: bool = True, run: bool = False):
        self.input_file = input_file
        self.output_file = output_file
        self.assemble = assemble
        self.run = run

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

        # Optionally assemble and link
        if self.assemble:
            exe_name = self._assemble_and_link()

            # Optionally run the executable
            if self.run and exe_name:
                self._run_executable(exe_name)

    def _load_source(self) -> str:
        with open(self.input_file, "r") as file:
            return file.read()

    def _assemble_and_link(self) -> str:
        """Assemble and link the generated assembly file to create an executable"""
        # Generate executable name from assembly file
        base_name = os.path.splitext(self.output_file)[0]
        exe_name = f"{base_name}.exe"

        print(f"\n=== ASSEMBLING AND LINKING ===")
        try:
            # Use gcc to assemble and link
            result = subprocess.run(
                ["gcc", self.output_file, "-o", exe_name],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                print(f"Successfully created executable: {exe_name}")
                return exe_name
            else:
                print(f"Assembly/linking failed:")
                print(result.stderr)
                return None
        except FileNotFoundError:
            print("Error: gcc not found. Please install gcc or MinGW.")
            print("You can manually assemble with: gcc", self.output_file, "-o", f"{base_name}.exe")
            return None

    def _run_executable(self, exe_name: str) -> None:
        """Run the compiled executable and display output"""
        print(f"\n=== RUNNING EXECUTABLE ===")
        try:
            # Use absolute path for reliability on Windows
            abs_exe_path = os.path.abspath(exe_name)

            result = subprocess.run(
                [abs_exe_path],
                capture_output=True,
                text=True,
                timeout=5
            )

            print(f"Exit code: {result.returncode}")

            if result.stdout:
                print(f"\nStdout:")
                print(result.stdout)

            if result.stderr:
                print(f"\nStderr:")
                print(result.stderr)

        except subprocess.TimeoutExpired:
            print("Error: Program execution timed out (5 seconds)")
        except Exception as e:
            print(f"Error running executable: {e}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python main.py <input.c> <output.s> [--no-assemble] [--run]")
        print("  --no-assemble: Only generate assembly, don't create executable")
        print("  --run: Automatically run the executable after compilation")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2]
    assemble = "--no-assemble" not in sys.argv
    run = "--run" in sys.argv

    compiler = MiniCCompiler(input_file, output_file, assemble, run)
    compiler.compile()
