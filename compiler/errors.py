"""Error handling for the Mini-C compiler"""

class CompilerError(Exception):
    """Base class for all compiler errors"""
    def __init__(self, message: str, line: int = None, column: int = None):
        self.message = message
        self.line = line
        self.column = column
        super().__init__(self._format_message())

    def _format_message(self) -> str:
        if self.line is not None and self.column is not None:
            return f"Error at line {self.line}:{self.column}: {self.message}"
        elif self.line is not None:
            return f"Error at line {self.line}: {self.message}"
        return f"Error: {self.message}"


class SemanticError(CompilerError):
    """Semantic analysis errors (type checking, scope, etc.)"""
    pass


class CodeGenError(CompilerError):
    """Code generation errors"""
    pass


class IRError(CompilerError):
    """Intermediate representation errors"""
    pass
