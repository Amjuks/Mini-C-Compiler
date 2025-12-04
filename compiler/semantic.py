"""Semantic analysis for the Mini-C compiler"""
from typing import Dict, List, Optional
from .ast import *
from .errors import SemanticError


class Symbol:
    """Represents a symbol in the symbol table"""
    def __init__(self, name: str, symbol_type: str, kind: str):
        self.name = name
        self.type = symbol_type  # e.g., "int", "void"
        self.kind = kind  # "variable", "function", "parameter"


class SymbolTable:
    """Symbol table for tracking variables and functions in scope"""
    def __init__(self, parent: Optional['SymbolTable'] = None):
        self.symbols: Dict[str, Symbol] = {}
        self.parent = parent

    def define(self, name: str, symbol_type: str, kind: str) -> None:
        """Define a new symbol in this scope"""
        if name in self.symbols:
            raise SemanticError(f"Symbol '{name}' already defined in this scope")
        self.symbols[name] = Symbol(name, symbol_type, kind)

    def resolve(self, name: str) -> Optional[Symbol]:
        """Resolve a symbol, checking parent scopes if needed"""
        if name in self.symbols:
            return self.symbols[name]
        if self.parent:
            return self.parent.resolve(name)
        return None

    def exists(self, name: str) -> bool:
        """Check if a symbol exists in this scope or parent scopes"""
        return self.resolve(name) is not None


class SemanticAnalyzer:
    """Performs semantic analysis on the AST"""
    def __init__(self):
        self.global_scope = SymbolTable()
        self.current_scope = self.global_scope
        self.current_function_type: Optional[str] = None

    def analyze(self, program: Program) -> None:
        """Main entry point for semantic analysis"""
        # First pass: collect all function declarations
        for decl in program.declarations:
            if isinstance(decl, FuncDecl):
                param_types = [p.type for p in decl.params]
                self.global_scope.define(decl.name, decl.type, "function")

        # Second pass: analyze each declaration
        for decl in program.declarations:
            self.analyze_declaration(decl)

    def analyze_declaration(self, decl: ASTNode) -> None:
        """Analyze a declaration"""
        if isinstance(decl, VarDecl):
            self.analyze_var_decl(decl)
        elif isinstance(decl, FuncDecl):
            self.analyze_func_decl(decl)

    def analyze_var_decl(self, decl: VarDecl) -> None:
        """Analyze a variable declaration"""
        # Check if initializer exists and has correct type
        if decl.initializer:
            init_type = self.analyze_expression(decl.initializer)
            if decl.type != "void" and init_type != decl.type:
                raise SemanticError(f"Type mismatch in variable '{decl.name}': expected {decl.type}, got {init_type}")

        # Add to current scope
        self.current_scope.define(decl.name, decl.type, "variable")

    def analyze_func_decl(self, decl: FuncDecl) -> None:
        """Analyze a function declaration"""
        self.current_function_type = decl.type

        # Create new scope for function
        self.current_scope = SymbolTable(self.current_scope)

        # Add parameters to scope
        for param in decl.params:
            self.current_scope.define(param.name, param.type, "parameter")

        # Analyze function body
        self.analyze_block(decl.body)

        # Return to parent scope
        self.current_scope = self.current_scope.parent
        self.current_function_type = None

    def analyze_block(self, block: Block) -> None:
        """Analyze a block statement"""
        # Create new scope for block
        self.current_scope = SymbolTable(self.current_scope)

        # Analyze declarations
        for decl in block.declarations:
            self.analyze_var_decl(decl)

        # Analyze statements
        for stmt in block.statements:
            self.analyze_statement(stmt)

        # Return to parent scope
        self.current_scope = self.current_scope.parent

    def analyze_statement(self, stmt: Statement) -> None:
        """Analyze a statement"""
        if isinstance(stmt, Block):
            self.analyze_block(stmt)
        elif isinstance(stmt, ExpressionStatement):
            self.analyze_expression(stmt.expression)
        elif isinstance(stmt, IfStatement):
            self.analyze_if_statement(stmt)
        elif isinstance(stmt, WhileStatement):
            self.analyze_while_statement(stmt)
        elif isinstance(stmt, ReturnStatement):
            self.analyze_return_statement(stmt)

    def analyze_if_statement(self, stmt: IfStatement) -> None:
        """Analyze an if statement"""
        # Check condition is valid
        self.analyze_expression(stmt.condition)

        # Analyze branches
        self.analyze_statement(stmt.then_branch)
        if stmt.else_branch:
            self.analyze_statement(stmt.else_branch)

    def analyze_while_statement(self, stmt: WhileStatement) -> None:
        """Analyze a while statement"""
        # Check condition is valid
        self.analyze_expression(stmt.condition)

        # Analyze body
        self.analyze_statement(stmt.body)

    def analyze_return_statement(self, stmt: ReturnStatement) -> None:
        """Analyze a return statement"""
        if self.current_function_type is None:
            raise SemanticError("Return statement outside of function")

        return_type = self.analyze_expression(stmt.expression)

        # Check return type matches function return type
        if return_type != self.current_function_type:
            raise SemanticError(
                f"Return type mismatch: expected {self.current_function_type}, got {return_type}"
            )

    def analyze_expression(self, expr: Expression) -> str:
        """Analyze an expression and return its type"""
        if isinstance(expr, Literal):
            return "int"  # All literals are int in Mini-C

        elif isinstance(expr, Variable):
            symbol = self.current_scope.resolve(expr.name)
            if not symbol:
                raise SemanticError(f"Undefined variable '{expr.name}'")
            if symbol.kind == "function":
                raise SemanticError(f"'{expr.name}' is a function, not a variable")
            return symbol.type

        elif isinstance(expr, Assignment):
            symbol = self.current_scope.resolve(expr.name)
            if not symbol:
                raise SemanticError(f"Undefined variable '{expr.name}'")
            if symbol.kind != "variable" and symbol.kind != "parameter":
                raise SemanticError(f"Cannot assign to '{expr.name}'")

            value_type = self.analyze_expression(expr.value)
            if value_type != symbol.type:
                raise SemanticError(
                    f"Type mismatch in assignment to '{expr.name}': expected {symbol.type}, got {value_type}"
                )
            return symbol.type

        elif isinstance(expr, Binary):
            left_type = self.analyze_expression(expr.left)
            right_type = self.analyze_expression(expr.right)

            # Both operands must be int
            if left_type != "int" or right_type != "int":
                raise SemanticError(f"Binary operator '{expr.operator}' requires int operands")

            return "int"

        elif isinstance(expr, Unary):
            operand_type = self.analyze_expression(expr.operand)

            # Unary operators only work on int
            if operand_type != "int":
                raise SemanticError(f"Unary operator '{expr.operator}' requires int operand")

            return "int"

        elif isinstance(expr, FunctionCall):
            symbol = self.current_scope.resolve(expr.name)
            if not symbol:
                raise SemanticError(f"Undefined function '{expr.name}'")
            if symbol.kind != "function":
                raise SemanticError(f"'{expr.name}' is not a function")

            # Check argument types (simplified - just verify they're valid expressions)
            for arg in expr.arguments:
                self.analyze_expression(arg)

            return symbol.type

        else:
            raise SemanticError(f"Unknown expression type: {type(expr).__name__}")
