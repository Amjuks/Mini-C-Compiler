from dataclasses import dataclass
from typing import List, Optional

# Base node
class ASTNode:
    pass

# Program & declarations
@dataclass
class Program(ASTNode):
    declarations: List[ASTNode]

@dataclass
class VarDecl(ASTNode):
    type: str
    name: str
    initializer: Optional[ASTNode]

@dataclass
class FuncDecl(ASTNode):
    type: str
    name: str
    params: List["Param"]
    body: "Block"

@dataclass
class Param(ASTNode):
    type: str
    name: str

# Statements
class Statement(ASTNode):
    pass

@dataclass
class Block(Statement):
    declarations: List[ASTNode]
    statements: List[Statement]

@dataclass
class ExpressionStatement(Statement):
    expression: ASTNode

@dataclass
class IfStatement(Statement):
    condition: ASTNode
    then_branch: Statement
    else_branch: Optional[Statement]

@dataclass
class WhileStatement(Statement):
    condition: ASTNode
    body: Statement

@dataclass
class ReturnStatement(Statement):
    expression: ASTNode

# Expressions
class Expression(ASTNode):
    pass

@dataclass
class Binary(Expression):
    left: Expression
    operator: str
    right: Expression

@dataclass
class Unary(Expression):
    operator: str
    operand: Expression

@dataclass
class Literal(Expression):
    value: str

@dataclass
class Variable(Expression):
    name: str

@dataclass
class Assignment(Expression):
    name: str
    value: Expression

@dataclass
class FunctionCall(Expression):
    name: str
    arguments: List[Expression]
