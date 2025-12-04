from typing import List
from .tokens import Token, TokenType

KEYWORDS = {"int", "return", "if", "while", "else", "void"}
OPERATORS = {"+", "-", "*", "/", "=", "==", "<", ">", "<=", ">="}
SYMBOLS = {";", "{", "}", "(", ")", ","}

class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.length = len(source)
        self.position = 0
        self.line = 1
        self.column = 1

    def run(self) -> List[Token]:
        tokens = []
        while not self._is_end():
            char = self._peek()

            if char.isspace():
                self._consume_whitespace()
                continue

            if char.isalpha() or char == "_":
                tokens.append(self._identifier())
                continue

            if char.isdigit():
                tokens.append(self._number())
                continue

            if self._match_operator():
                tokens.append(self._operator())
                continue

            if char in SYMBOLS:
                tokens.append(self._symbol())
                continue

            raise SyntaxError(f"Unexpected character '{char}' at {self.line}:{self.column}")

        tokens.append(Token(TokenType.EOF, "", self.line, self.column))
        return tokens

    # Private helpers
    def _is_end(self) -> bool:
        return self.position >= self.length

    def _peek(self) -> str:
        return self.source[self.position]

    def _advance(self) -> str:
        char = self.source[self.position]
        self.position += 1
        self.column += 1
        return char

    def _consume_whitespace(self) -> None:
        while not self._is_end() and self._peek().isspace():
            if self._peek() == "\n":
                self.line += 1
                self.column = 1
            else:
                self.column += 1
            self.position += 1

    def _identifier(self) -> Token:
        start_pos = self.position
        while not self._is_end() and (self._peek().isalnum() or self._peek() == "_"):
            self._advance()
        value = self.source[start_pos:self.position]
        token_type = TokenType.KEYWORD if value in KEYWORDS else TokenType.IDENTIFIER
        return Token(token_type, value, self.line, self.column)

    def _number(self) -> Token:
        start_pos = self.position
        while not self._is_end() and self._peek().isdigit():
            self._advance()
        value = self.source[start_pos:self.position]
        return Token(TokenType.NUMBER, value, self.line, self.column)

    def _match_operator(self) -> bool:
        return self.source[self.position:self.position + 2] in OPERATORS or self._peek() in OPERATORS

    def _operator(self) -> Token:
        if self.source[self.position:self.position + 2] in OPERATORS:
            value = self.source[self.position:self.position + 2]
            self.position += 2
        else:
            value = self._advance()

        return Token(TokenType.OPERATOR, value, self.line, self.column)

    def _symbol(self) -> Token:
        value = self._advance()
        return Token(TokenType.SYMBOL, value, self.line, self.column)
