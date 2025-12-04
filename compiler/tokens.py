from enum import Enum, auto
from dataclasses import dataclass

class TokenType(Enum):
    IDENTIFIER = auto()
    NUMBER = auto()
    KEYWORD = auto()
    SYMBOL = auto()
    OPERATOR = auto()
    EOF = auto()

@dataclass
class Token:
    type: TokenType
    value: str
    line: int
    column: int
