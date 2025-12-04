"""Code generator for x86-32 assembly (cdecl calling convention)"""
from typing import List, Dict
from .ir import *
from .errors import CodeGenError


class CodeGenerator:
    """Generates x86-32 assembly from IR instructions"""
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
            self.stack_offset += 4  # Allocate 4 bytes (32-bit)
            self.variable_map[name] = self.stack_offset

        offset = self.variable_map[name]
        return f"-{offset}(%ebp)"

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

        self.emit(f"    .globl _{instr.name}")
        self.emit(f"_{instr.name}:")
        self.emit("    pushl %ebp")
        self.emit("    movl %esp, %ebp")

        # We'll allocate stack space after we know how much we need
        # For now, allocate a reasonable amount (256 bytes)
        self.emit("    subl $256, %esp")
        self.emit("")

        # x86-32 cdecl calling convention: all params on stack
        # Parameters are at ebp+8, ebp+12, ebp+16, etc.
        # Copy them to local stack locations for easier access
        for i, param in enumerate(instr.params):
            self.stack_offset += 4
            self.variable_map[param] = self.stack_offset
            # Load parameter from caller's stack frame
            self.emit(f"    movl {8 + i * 4}(%ebp), %eax")
            # Store to our local stack frame
            self.emit(f"    movl %eax, -{self.stack_offset}(%ebp)")

        if instr.params:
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
            self.emit(f"    movl ${src}, {dest_loc}")
        else:
            # Source is a variable
            src_loc = self.get_location(src)
            self.emit(f"    movl {src_loc}, %eax")
            self.emit(f"    movl %eax, {dest_loc}")

    def gen_binary_op(self, instr: BinaryOp) -> None:
        """Generate binary operation"""
        left = instr.left
        right = instr.right
        dest_loc = self.get_location(instr.dest)

        # Load left operand into eax
        if left.isdigit() or (left.startswith('-') and left[1:].isdigit()):
            self.emit(f"    movl ${left}, %eax")
        else:
            left_loc = self.get_location(left)
            self.emit(f"    movl {left_loc}, %eax")

        # Load right operand into ebx
        if right.isdigit() or (right.startswith('-') and right[1:].isdigit()):
            self.emit(f"    movl ${right}, %ebx")
        else:
            right_loc = self.get_location(right)
            self.emit(f"    movl {right_loc}, %ebx")

        # Perform operation
        if instr.op == "+":
            self.emit("    addl %ebx, %eax")
        elif instr.op == "-":
            self.emit("    subl %ebx, %eax")
        elif instr.op == "*":
            self.emit("    imull %ebx, %eax")
        elif instr.op == "/":
            self.emit("    cdq")  # Sign extend eax into edx:eax
            self.emit("    idivl %ebx")
        elif instr.op == "==":
            self.emit("    cmpl %ebx, %eax")
            self.emit("    sete %al")
            self.emit("    movzbl %al, %eax")
        elif instr.op == "<":
            self.emit("    cmpl %ebx, %eax")
            self.emit("    setl %al")
            self.emit("    movzbl %al, %eax")
        elif instr.op == ">":
            self.emit("    cmpl %ebx, %eax")
            self.emit("    setg %al")
            self.emit("    movzbl %al, %eax")
        elif instr.op == "<=":
            self.emit("    cmpl %ebx, %eax")
            self.emit("    setle %al")
            self.emit("    movzbl %al, %eax")
        elif instr.op == ">=":
            self.emit("    cmpl %ebx, %eax")
            self.emit("    setge %al")
            self.emit("    movzbl %al, %eax")
        else:
            raise CodeGenError(f"Unknown binary operator: {instr.op}")

        # Store result
        self.emit(f"    movl %eax, {dest_loc}")

    def gen_unary_op(self, instr: UnaryOp) -> None:
        """Generate unary operation"""
        operand = instr.operand
        dest_loc = self.get_location(instr.dest)

        # Load operand into eax
        if operand.isdigit() or (operand.startswith('-') and operand[1:].isdigit()):
            self.emit(f"    movl ${operand}, %eax")
        else:
            operand_loc = self.get_location(operand)
            self.emit(f"    movl {operand_loc}, %eax")

        # Perform operation
        if instr.op == "-":
            self.emit("    negl %eax")
        else:
            raise CodeGenError(f"Unknown unary operator: {instr.op}")

        # Store result
        self.emit(f"    movl %eax, {dest_loc}")

    def gen_jump(self, instr: Jump) -> None:
        """Generate unconditional jump"""
        self.emit(f"    jmp .{self.current_function}_{instr.label}")

    def gen_conditional_jump(self, instr: ConditionalJump) -> None:
        """Generate conditional jump"""
        condition = instr.condition

        # Load condition into eax
        if condition.isdigit() or (condition.startswith('-') and condition[1:].isdigit()):
            self.emit(f"    movl ${condition}, %eax")
        else:
            cond_loc = self.get_location(condition)
            self.emit(f"    movl {cond_loc}, %eax")

        # Test if non-zero (true)
        self.emit("    testl %eax, %eax")
        self.emit(f"    jnz .{self.current_function}_{instr.label}")

    def gen_call(self, instr) -> None:
        """Generate function call"""
        # x86-32 cdecl calling convention: push arguments right-to-left
        for arg in reversed(instr.args):
            if arg.isdigit() or (arg.startswith('-') and arg[1:].isdigit()):
                self.emit(f"    pushl ${arg}")
            else:
                arg_loc = self.get_location(arg)
                self.emit(f"    movl {arg_loc}, %eax")
                self.emit("    pushl %eax")

        # Call the function
        self.emit(f"    call _{instr.func}")

        # Clean up stack (caller's responsibility in cdecl)
        if len(instr.args) > 0:
            self.emit(f"    addl ${len(instr.args) * 4}, %esp")

        # Store return value
        dest_loc = self.get_location(instr.dest)
        self.emit(f"    movl %eax, {dest_loc}")

    def gen_return(self, instr: Return) -> None:
        """Generate return statement"""
        if instr.value:
            # Load return value into eax
            if instr.value.isdigit() or (instr.value.startswith('-') and instr.value[1:].isdigit()):
                self.emit(f"    movl ${instr.value}, %eax")
            else:
                value_loc = self.get_location(instr.value)
                self.emit(f"    movl {value_loc}, %eax")

        # Epilogue
        self.emit("    movl %ebp, %esp")
        self.emit("    popl %ebp")
        self.emit("    ret")
