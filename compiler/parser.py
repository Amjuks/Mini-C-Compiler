from typing import List, Optional
from .tokens import Token, TokenType
from .ast import *

class ParseError(Exception):
    """Custom exception for parse errors"""
    pass

class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.current = 0

    def peek(self) -> Token:
        """Look at current token without consuming it"""
        return self.tokens[self.current]

    def previous(self) -> Token:
        """Get the previously consumed token"""
        return self.tokens[self.current - 1]

    def advance(self) -> Token:
        """Consume and return current token"""
        if not self.is_at_end():
            self.current += 1
        return self.previous()

    def is_at_end(self) -> bool:
        """Check if we've reached EOF"""
        return self.peek().type == TokenType.EOF

    def check(self, token_type: TokenType) -> bool:
        """Check if current token matches given type"""
        if self.is_at_end():
            return False
        return self.peek().type == token_type

    def check_value(self, value: str) -> bool:
        """Check if current token has given value"""
        if self.is_at_end():
            return False
        return self.peek().value == value

    def match(self, *token_types: TokenType) -> bool:
        """Check if current token matches any given type and consume if so"""
        for token_type in token_types:
            if self.check(token_type):
                self.advance()
                return True
        return False

    def expect(self, token_type: TokenType, message: str) -> Token:
        """Consume token of given type or raise error"""
        if self.check(token_type):
            return self.advance()
        current = self.peek()
        raise ParseError(f"{message} at line {current.line}:{current.column}. Got '{current.value}'")

    def expect_value(self, value: str, message: str) -> Token:
        """Consume token with given value or raise error"""
        if self.check_value(value):
            return self.advance()
        current = self.peek()
        raise ParseError(f"{message} at line {current.line}:{current.column}. Got '{current.value}'")

    def parse_expression(self) -> Expression:
        """Parse an expression (entry point)"""
        return self.parse_assignment()

    def parse_assignment(self) -> Expression:
        """Parse assignment: IDENTIFIER = assignment | equality"""
        expr = self.parse_equality()

        if isinstance(expr, Variable) and self.check(TokenType.OPERATOR) and self.check_value("="):
            name = expr.name
            self.advance()  
            value = self.parse_assignment()  
            return Assignment(name=name, value=value)

        return expr

    def parse_equality(self) -> Expression:
        """Parse equality: comparison (("==") comparison)*"""
        expr = self.parse_comparison()

        while self.check(TokenType.OPERATOR) and self.check_value("=="):
            operator = self.advance().value
            right = self.parse_comparison()
            expr = Binary(left=expr, operator=operator, right=right)

        return expr

    def parse_comparison(self) -> Expression:
        """Parse comparison: addition (("<" | ">" | "<=" | ">=") addition)*"""
        expr = self.parse_addition()

        while self.check(TokenType.OPERATOR) and self.check_value_in(["<", ">", "<=", ">="]):
            operator = self.advance().value
            right = self.parse_addition()
            expr = Binary(left=expr, operator=operator, right=right)

        return expr

    def parse_addition(self) -> Expression:
        """Parse addition/subtraction: multiplication (("+" | "-") multiplication)*"""
        expr = self.parse_multiplication()

        while self.check(TokenType.OPERATOR) and self.check_value_in(["+", "-"]):
            operator = self.advance().value
            right = self.parse_multiplication()
            expr = Binary(left=expr, operator=operator, right=right)

        return expr

    def parse_multiplication(self) -> Expression:
        """Parse multiplication/division: unary (("*" | "/") unary)*"""
        expr = self.parse_unary()

        while self.check(TokenType.OPERATOR) and self.check_value_in(["*", "/"]):
            operator = self.advance().value
            right = self.parse_unary()
            expr = Binary(left=expr, operator=operator, right=right)

        return expr

    def parse_unary(self) -> Expression:
        """Parse unary: ("-") unary | primary"""
        if self.check(TokenType.OPERATOR) and self.check_value("-"):
            operator = self.advance().value
            operand = self.parse_unary()
            return Unary(operator=operator, operand=operand)

        return self.parse_primary()

    def parse_primary(self) -> Expression:
        """Parse primary: NUMBER | IDENTIFIER | IDENTIFIER "(" arguments ")" | "(" expression ")" """
        
        if self.check(TokenType.NUMBER):
            value = self.advance().value
            return Literal(value=value)

        if self.check(TokenType.IDENTIFIER):
            name = self.advance().value

            if self.check(TokenType.SYMBOL) and self.check_value("("):
                self.advance()  
                arguments = self.parse_arguments()
                self.expect_value(")", "Expected ')' after arguments")
                return FunctionCall(name=name, arguments=arguments)

            return Variable(name=name)

        if self.check(TokenType.SYMBOL) and self.check_value("("):
            self.advance()  
            expr = self.parse_expression()
            self.expect_value(")", "Expected ')' after expression")
            return expr

        current = self.peek()
        raise ParseError(f"Expected expression at line {current.line}:{current.column}. Got '{current.value}'")

    def check_value_in(self, values: List[str]) -> bool:
        """Helper to check if current token value is in a list of values"""
        return any(self.check_value(v) for v in values)

    def parse_arguments(self) -> List[Expression]:
        """Parse function call arguments: (expression ("," expression)*)? """
        arguments = []

        if self.check_value(")"):
            return arguments

        arguments.append(self.parse_expression())

        while self.check_value(","):
            self.advance()  
            arguments.append(self.parse_expression())

        return arguments

    def parse_statement(self) -> Statement:
        """Parse a statement (dispatcher)"""
        
        if self.check(TokenType.KEYWORD) and self.check_value("return"):
            return self.parse_return_statement()

        if self.check(TokenType.KEYWORD) and self.check_value("if"):
            return self.parse_if_statement()

        if self.check(TokenType.KEYWORD) and self.check_value("while"):
            return self.parse_while_statement()

        if self.check(TokenType.SYMBOL) and self.check_value("{"):
            return self.parse_block()

        return self.parse_expression_statement()

    def parse_block(self) -> Block:
        """Parse block: "{" declaration* statement* "}" """
        self.expect_value("{", "Expected '{'")

        declarations = []
        statements = []

        while not self.check_value("}") and not self.is_at_end():
            
            if self.check(TokenType.KEYWORD) and self.check_value_in(["int", "void"]):

                declarations.append(self.parse_var_declaration())
            else:
                statements.append(self.parse_statement())

        self.expect_value("}", "Expected '}'")
        return Block(declarations=declarations, statements=statements)

    def parse_expression_statement(self) -> ExpressionStatement:
        """Parse expression statement: expression ";" """
        expr = self.parse_expression()
        self.expect_value(";", "Expected ';' after expression")
        return ExpressionStatement(expression=expr)

    def parse_if_statement(self) -> IfStatement:
        """Parse if: "if" "(" expression ")" statement ("else" statement)? """
        self.expect_value("if", "Expected 'if'")
        self.expect_value("(", "Expected '(' after 'if'")
        condition = self.parse_expression()
        self.expect_value(")", "Expected ')' after condition")

        then_branch = self.parse_statement()

        else_branch = None
        if self.check(TokenType.KEYWORD) and self.check_value("else"):
            self.advance()  
            else_branch = self.parse_statement()

        return IfStatement(condition=condition, then_branch=then_branch, else_branch=else_branch)

    def parse_while_statement(self) -> WhileStatement:
        """Parse while: "while" "(" expression ")" statement """
        self.expect_value("while", "Expected 'while'")
        self.expect_value("(", "Expected '(' after 'while'")
        condition = self.parse_expression()
        self.expect_value(")", "Expected ')' after condition")

        body = self.parse_statement()

        return WhileStatement(condition=condition, body=body)

    def parse_return_statement(self) -> ReturnStatement:
        """Parse return: "return" expression ";" """
        self.expect_value("return", "Expected 'return'")
        expr = self.parse_expression()
        self.expect_value(";", "Expected ';' after return value")
        return ReturnStatement(expression=expr)

    def parse_declaration(self) -> ASTNode:
        """Parse a declaration (var or function)"""
        
        if not (self.check(TokenType.KEYWORD) and self.check_value_in(["int", "void"])):
            raise ParseError("Expected type keyword 'int' or 'void'")

        if self.current + 2 < len(self.tokens) and self.tokens[self.current + 2].value == "(":
            return self.parse_function_declaration()
        else:
            return self.parse_var_declaration()

    def parse_var_declaration(self) -> VarDecl:
        """Parse variable declaration: type IDENTIFIER ("=" expression)? ";" """
        
        type_token = self.expect(TokenType.KEYWORD, "Expected type")
        var_type = type_token.value

        name_token = self.expect(TokenType.IDENTIFIER, "Expected variable name")
        name = name_token.value

        initializer = None
        if self.check(TokenType.OPERATOR) and self.check_value("="):
            self.advance()  
            initializer = self.parse_expression()

        self.expect_value(";", "Expected ';' after variable declaration")

        return VarDecl(type=var_type, name=name, initializer=initializer)

    def parse_function_declaration(self) -> FuncDecl:
        """Parse function declaration: type IDENTIFIER "(" parameters? ")" block """
        
        type_token = self.expect(TokenType.KEYWORD, "Expected return type")
        return_type = type_token.value

        name_token = self.expect(TokenType.IDENTIFIER, "Expected function name")
        name = name_token.value

        self.expect_value("(", "Expected '(' after function name")
        params = self.parse_parameters()
        self.expect_value(")", "Expected ')' after parameters")

        body = self.parse_block()

        return FuncDecl(type=return_type, name=name, params=params, body=body)

    def parse_parameters(self) -> List[Param]:
        """Parse function parameters: (type IDENTIFIER ("," type IDENTIFIER)*)? """
        params = []

        if self.check_value(")"):
            return params

        if self.check(TokenType.KEYWORD):
            param_type = self.advance().value
            param_name = self.expect(TokenType.IDENTIFIER, "Expected parameter name").value
            params.append(Param(type=param_type, name=param_name))

            while self.check_value(","):
                self.advance()  
                param_type = self.expect(TokenType.KEYWORD, "Expected parameter type").value
                param_name = self.expect(TokenType.IDENTIFIER, "Expected parameter name").value
                params.append(Param(type=param_type, name=param_name))

        return params

    def parse(self) -> Program:
        """Main parsing entry point - parse the entire program"""
        declarations = []

        while not self.is_at_end():
            declarations.append(self.parse_declaration())

        return Program(declarations=declarations)