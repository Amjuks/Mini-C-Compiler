"""Intermediate representation generator for the Mini-C compiler"""
from typing import List, Optional
from .ast import *
from .errors import IRError


class IRInstruction:
    """Base class for IR instructions"""
    pass


class Label(IRInstruction):
    """Label instruction for control flow"""
    def __init__(self, name: str):
        self.name = name

    def __str__(self):
        return f"{self.name}:"


class BinaryOp(IRInstruction):
    """Three-address code binary operation: dest = left op right"""
    def __init__(self, dest: str, left: str, op: str, right: str):
        self.dest = dest
        self.left = left
        self.op = op
        self.right = right

    def __str__(self):
        return f"{self.dest} = {self.left} {self.op} {self.right}"


class UnaryOp(IRInstruction):
    """Unary operation: dest = op operand"""
    def __init__(self, dest: str, op: str, operand: str):
        self.dest = dest
        self.op = op
        self.operand = operand

    def __str__(self):
        return f"{self.dest} = {self.op}{self.operand}"


class Copy(IRInstruction):
    """Copy/assignment: dest = src"""
    def __init__(self, dest: str, src: str):
        self.dest = dest
        self.src = src

    def __str__(self):
        return f"{self.dest} = {self.src}"


class Jump(IRInstruction):
    """Unconditional jump: goto label"""
    def __init__(self, label: str):
        self.label = label

    def __str__(self):
        return f"goto {self.label}"


class ConditionalJump(IRInstruction):
    """Conditional jump: if condition goto label"""
    def __init__(self, condition: str, label: str):
        self.condition = condition
        self.label = label

    def __str__(self):
        return f"if {self.condition} goto {self.label}"


class FunctionStart(IRInstruction):
    """Mark the start of a function"""
    def __init__(self, name: str, params: List[str]):
        self.name = name
        self.params = params

    def __str__(self):
        params_str = ", ".join(self.params)
        return f"function {self.name}({params_str}):"


class FunctionEnd(IRInstruction):
    """Mark the end of a function"""
    def __init__(self, name: str):
        self.name = name

    def __str__(self):
        return f"end function {self.name}"


class Return(IRInstruction):
    """Return statement: return value"""
    def __init__(self, value: Optional[str] = None):
        self.value = value

    def __str__(self):
        if self.value:
            return f"return {self.value}"
        return "return"


class Call(IRInstruction):
    """Function call: dest = call func(args)"""
    def __init__(self, dest: str, func: str, args: List[str]):
        self.dest = dest
        self.func = func
        self.args = args

    def __str__(self):
        args_str = ", ".join(self.args)
        return f"{self.dest} = call {self.func}({args_str})"


class IRGenerator:
    """Generates intermediate representation from AST"""
    def __init__(self):
        self.instructions: List[IRInstruction] = []
        self.temp_counter = 0
        self.label_counter = 0

    def new_temp(self) -> str:
        """Generate a new temporary variable name"""
        temp = f"t{self.temp_counter}"
        self.temp_counter += 1
        return temp

    def new_label(self) -> str:
        """Generate a new label name"""
        label = f"L{self.label_counter}"
        self.label_counter += 1
        return label

    def generate(self, program: Program) -> List[IRInstruction]:
        """Main entry point for IR generation"""
        for decl in program.declarations:
            self.gen_declaration(decl)
        return self.instructions

    def gen_declaration(self, decl: ASTNode) -> None:
        """Generate IR for a declaration"""
        if isinstance(decl, VarDecl):
            self.gen_var_decl(decl)
        elif isinstance(decl, FuncDecl):
            self.gen_func_decl(decl)

    def gen_var_decl(self, decl: VarDecl) -> None:
        """Generate IR for variable declaration"""
        if decl.initializer:
            result = self.gen_expression(decl.initializer)
            self.instructions.append(Copy(decl.name, result))

    def gen_func_decl(self, decl: FuncDecl) -> None:
        """Generate IR for function declaration"""
        param_names = [p.name for p in decl.params]
        self.instructions.append(FunctionStart(decl.name, param_names))

        # Generate body
        self.gen_block(decl.body)

        self.instructions.append(FunctionEnd(decl.name))

    def gen_block(self, block: Block) -> None:
        """Generate IR for a block"""
        # Generate declarations
        for decl in block.declarations:
            self.gen_var_decl(decl)

        # Generate statements
        for stmt in block.statements:
            self.gen_statement(stmt)

    def gen_statement(self, stmt: Statement) -> None:
        """Generate IR for a statement"""
        if isinstance(stmt, Block):
            self.gen_block(stmt)
        elif isinstance(stmt, ExpressionStatement):
            self.gen_expression(stmt.expression)
        elif isinstance(stmt, IfStatement):
            self.gen_if_statement(stmt)
        elif isinstance(stmt, WhileStatement):
            self.gen_while_statement(stmt)
        elif isinstance(stmt, ReturnStatement):
            self.gen_return_statement(stmt)

    def gen_if_statement(self, stmt: IfStatement) -> None:
        """Generate IR for if statement"""
        # Generate condition
        condition = self.gen_expression(stmt.condition)

        if stmt.else_branch:
            # if-else: if condition goto then_label
            #          goto else_label
            #          then_label: then_branch goto end_label
            #          else_label: else_branch
            #          end_label:
            then_label = self.new_label()
            else_label = self.new_label()
            end_label = self.new_label()

            self.instructions.append(ConditionalJump(condition, then_label))
            self.instructions.append(Jump(else_label))

            self.instructions.append(Label(then_label))
            self.gen_statement(stmt.then_branch)
            self.instructions.append(Jump(end_label))

            self.instructions.append(Label(else_label))
            self.gen_statement(stmt.else_branch)

            self.instructions.append(Label(end_label))
        else:
            # if only: if condition goto then_label
            #          goto end_label
            #          then_label: then_branch
            #          end_label:
            then_label = self.new_label()
            end_label = self.new_label()

            self.instructions.append(ConditionalJump(condition, then_label))
            self.instructions.append(Jump(end_label))

            self.instructions.append(Label(then_label))
            self.gen_statement(stmt.then_branch)

            self.instructions.append(Label(end_label))

    def gen_while_statement(self, stmt: WhileStatement) -> None:
        """Generate IR for while statement"""
        # while: start_label: if condition goto body_label
        #                     goto end_label
        #        body_label: body goto start_label
        #        end_label:
        start_label = self.new_label()
        body_label = self.new_label()
        end_label = self.new_label()

        self.instructions.append(Label(start_label))
        condition = self.gen_expression(stmt.condition)
        self.instructions.append(ConditionalJump(condition, body_label))
        self.instructions.append(Jump(end_label))

        self.instructions.append(Label(body_label))
        self.gen_statement(stmt.body)
        self.instructions.append(Jump(start_label))

        self.instructions.append(Label(end_label))

    def gen_return_statement(self, stmt: ReturnStatement) -> None:
        """Generate IR for return statement"""
        result = self.gen_expression(stmt.expression)
        self.instructions.append(Return(result))

    def gen_expression(self, expr: Expression) -> str:
        """Generate IR for expression and return the result variable"""
        if isinstance(expr, Literal):
            return expr.value

        elif isinstance(expr, Variable):
            return expr.name

        elif isinstance(expr, Assignment):
            value = self.gen_expression(expr.value)
            self.instructions.append(Copy(expr.name, value))
            return expr.name

        elif isinstance(expr, Binary):
            left = self.gen_expression(expr.left)
            right = self.gen_expression(expr.right)
            result = self.new_temp()
            self.instructions.append(BinaryOp(result, left, expr.operator, right))
            return result

        elif isinstance(expr, Unary):
            operand = self.gen_expression(expr.operand)
            result = self.new_temp()
            self.instructions.append(UnaryOp(result, expr.operator, operand))
            return result

        elif isinstance(expr, FunctionCall):
            # Evaluate arguments
            arg_temps = []
            for arg in expr.arguments:
                arg_temps.append(self.gen_expression(arg))

            # Generate call instruction
            result = self.new_temp()
            self.instructions.append(Call(result, expr.name, arg_temps))
            return result

        else:
            raise IRError(f"Unknown expression type: {type(expr).__name__}")
