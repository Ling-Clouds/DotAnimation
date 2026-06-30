"""表达式引擎错误类型."""


class ExpressionError(Exception):
    """表达式相关错误的基类."""

    def __init__(self, message: str, line: int = 1, col: int = 1):
        super().__init__(message)
        self.message = message
        self.line = line
        self.col = col

    def __str__(self):
        return f"[{self.line}:{self.col}] {self.message}"


class LexerError(ExpressionError):
    """词法分析错误."""


class ParseError(ExpressionError):
    """语法分析错误."""


class SemanticError(ExpressionError):
    """语义检查错误（未知变量、未知函数等）."""


class RuntimeError_(ExpressionError):
    """运行时错误（除零、定义域外等）. 注意: 命名为 RuntimeError_ 避免与内置 RuntimeError 冲突."""


class CompileError(ExpressionError):
    """编译错误."""
