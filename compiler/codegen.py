"""Code generator for x86-64 assembly"""
from typing import List, Dict, Set
from .ir import *
from .errors import CodeGenError


class CodeGenerator:
    """Generates x86-64 assembly from IR instructions"""
    def __init__(self, instructions: List[IRInstruction]):
        self.instructions = instructions
        self.output: List[str] = []
        self.variable_map: Dict[str, int] = {}  # Maps variables to stack offsets
        self.stack_offset = 0
        self.current_function: str = ""

    def generate(self) -> str:
        """Main entry point for code generation"""
        # Generate assembly header
        self.emit_header()

        # Process each IR instruction
        for instr in self.instructions:
            self.gen_instruction(instr)

        return "\n".join(self.output)

    def emit_header(self) -> None:
        """Emit assembly header"""
        self.output.append("    .intel_syntax noprefix")
        self.output.append("    .text")
        self.output.append("")

    def emit(self, line: str) -> None:
        """Emit a line of assembly code"""
        self.output.append(line)

    def get_location(self, name: str) -> str:
        """Get the memory location for a variable/temp"""
        # Check if it's a constant
        if name.isdigit() or (name.startswith('-') and name[1:].isdigit()):
            return name

        # Otherwise it's a variable or temp - allocate on stack if needed
        if name not in self.variable_map:
            self.stack_offset += 8  # Allocate 8 bytes (64-bit)
            self.variable_map[name] = self.stack_offset

        offset = self.variable_map[name]
        return f"QWORD PTR [rbp-{offset}]"

    def gen_instruction(self, instr: IRInstruction) -> None:
        """Generate assembly for an IR instruction"""
        if isinstance(instr, FunctionStart):
            self.gen_function_start(instr)
        elif isinstance(instr, FunctionEnd):
            self.gen_function_end(instr)
        elif isinstance(instr, Label):
            self.gen_label(instr)
        elif isinstance(instr, Copy):
            self.gen_copy(instr)
        elif isinstance(instr, BinaryOp):
            self.gen_binary_op(instr)
        elif isinstance(instr, UnaryOp):
            self.gen_unary_op(instr)
        elif isinstance(instr, Jump):
            self.gen_jump(instr)
        elif isinstance(instr, ConditionalJump):
            self.gen_conditional_jump(instr)
        elif isinstance(instr, Call):
            self.gen_call(instr)
        elif isinstance(instr, Return):
            self.gen_return(instr)

    def gen_function_start(self, instr: FunctionStart) -> None:
        """Generate function prologue"""
        self.current_function = instr.name
        self.variable_map = {}  # Reset variable map for new function
        self.stack_offset = 0

        # Map parameters to their locations
        # For simplicity, we'll store parameters on the stack
        # In real x86-64, first 6 args go in rdi, rsi, rdx, rcx, r8, r9
        for i, param in enumerate(instr.params):
            self.stack_offset += 8
            self.variable_map[param] = self.stack_offset

        self.emit(f"    .globl {instr.name}")
        self.emit(f"{instr.name}:")
        self.emit("    push rbp")
        self.emit("    mov rbp, rsp")

        # We'll allocate stack space after we know how much we need
        # For now, allocate a reasonable amount (256 bytes)
        self.emit("    sub rsp, 256")
        self.emit("")

    def gen_function_end(self, instr: FunctionEnd) -> None:
        """Generate function epilogue"""
        self.emit("")

    def gen_label(self, instr: Label) -> None:
        """Generate a label"""
        self.emit(f".{self.current_function}_{instr.name}:")

    def gen_copy(self, instr: Copy) -> None:
        """Generate copy/assignment: dest = src"""
        src = instr.src
        dest_loc = self.get_location(instr.dest)

        # If source is a constant
        if src.isdigit() or (src.startswith('-') and src[1:].isdigit()):
            self.emit(f"    mov {dest_loc}, {src}")
        else:
            # Source is a variable
            src_loc = self.get_location(src)
            self.emit(f"    mov rax, {src_loc}")
            self.emit(f"    mov {dest_loc}, rax")

    def gen_binary_op(self, instr: BinaryOp) -> None:
        """Generate binary operation"""
        left = instr.left
        right = instr.right
        dest_loc = self.get_location(instr.dest)

        # Load left operand into rax
        if left.isdigit() or (left.startswith('-') and left[1:].isdigit()):
            self.emit(f"    mov rax, {left}")
        else:
            left_loc = self.get_location(left)
            self.emit(f"    mov rax, {left_loc}")

        # Load right operand into rbx
        if right.isdigit() or (right.startswith('-') and right[1:].isdigit()):
            self.emit(f"    mov rbx, {right}")
        else:
            right_loc = self.get_location(right)
            self.emit(f"    mov rbx, {right_loc}")

        # Perform operation
        if instr.op == "+":
            self.emit("    add rax, rbx")
        elif instr.op == "-":
            self.emit("    sub rax, rbx")
        elif instr.op == "*":
            self.emit("    imul rax, rbx")
        elif instr.op == "/":
            self.emit("    cqo")  # Sign extend rax into rdx:rax
            self.emit("    idiv rbx")
        elif instr.op == "==":
            self.emit("    cmp rax, rbx")
            self.emit("    sete al")
            self.emit("    movzx rax, al")
        elif instr.op == "<":
            self.emit("    cmp rax, rbx")
            self.emit("    setl al")
            self.emit("    movzx rax, al")
        elif instr.op == ">":
            self.emit("    cmp rax, rbx")
            self.emit("    setg al")
            self.emit("    movzx rax, al")
        elif instr.op == "<=":
            self.emit("    cmp rax, rbx")
            self.emit("    setle al")
            self.emit("    movzx rax, al")
        elif instr.op == ">=":
            self.emit("    cmp rax, rbx")
            self.emit("    setge al")
            self.emit("    movzx rax, al")
        else:
            raise CodeGenError(f"Unknown binary operator: {instr.op}")

        # Store result
        self.emit(f"    mov {dest_loc}, rax")

    def gen_unary_op(self, instr: UnaryOp) -> None:
        """Generate unary operation"""
        operand = instr.operand
        dest_loc = self.get_location(instr.dest)

        # Load operand into rax
        if operand.isdigit() or (operand.startswith('-') and operand[1:].isdigit()):
            self.emit(f"    mov rax, {operand}")
        else:
            operand_loc = self.get_location(operand)
            self.emit(f"    mov rax, {operand_loc}")

        # Perform operation
        if instr.op == "-":
            self.emit("    neg rax")
        else:
            raise CodeGenError(f"Unknown unary operator: {instr.op}")

        # Store result
        self.emit(f"    mov {dest_loc}, rax")

    def gen_jump(self, instr: Jump) -> None:
        """Generate unconditional jump"""
        self.emit(f"    jmp .{self.current_function}_{instr.label}")

    def gen_conditional_jump(self, instr: ConditionalJump) -> None:
        """Generate conditional jump"""
        condition = instr.condition

        # Load condition into rax
        if condition.isdigit() or (condition.startswith('-') and condition[1:].isdigit()):
            self.emit(f"    mov rax, {condition}")
        else:
            cond_loc = self.get_location(condition)
            self.emit(f"    mov rax, {cond_loc}")

        # Test if non-zero (true)
        self.emit("    test rax, rax")
        self.emit(f"    jnz .{self.current_function}_{instr.label}")

    def gen_call(self, instr) -> None:
        """Generate function call"""
        # Simplified calling convention - push args in reverse order
        # In proper x86-64, first 6 args go in rdi, rsi, rdx, rcx, r8, r9
        for arg in reversed(instr.args):
            if arg.isdigit() or (arg.startswith('-') and arg[1:].isdigit()):
                self.emit(f"    push {arg}")
            else:
                arg_loc = self.get_location(arg)
                self.emit(f"    mov rax, {arg_loc}")
                self.emit("    push rax")

        # Call the function
        self.emit(f"    call {instr.func}")

        # Clean up stack (pop arguments)
        if len(instr.args) > 0:
            self.emit(f"    add rsp, {len(instr.args) * 8}")

        # Store return value
        dest_loc = self.get_location(instr.dest)
        self.emit(f"    mov {dest_loc}, rax")

    def gen_return(self, instr: Return) -> None:
        """Generate return statement"""
        if instr.value:
            # Load return value into rax
            if instr.value.isdigit() or (instr.value.startswith('-') and instr.value[1:].isdigit()):
                self.emit(f"    mov rax, {instr.value}")
            else:
                value_loc = self.get_location(instr.value)
                self.emit(f"    mov rax, {value_loc}")

        # Epilogue
        self.emit("    mov rsp, rbp")
        self.emit("    pop rbp")
        self.emit("    ret")
