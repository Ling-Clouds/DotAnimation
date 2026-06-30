"""表达式求值器 — 统一的表达式引擎入口."""

from typing import Any, Callable

from .lexer import Lexer
from .parser import Parser, ASTNode
from .compiler import Compiler


class ExpressionEngine:
    """表达式引擎 — 解析、编译、求值的统一入口.

    用法:
        engine = ExpressionEngine()
        fn = engine.compile("sin(t) + 1")
        result = fn({"t": 3.14})
    """

    def __init__(self):
        self._compiler = Compiler()
        self._cache: dict[str, Callable[[dict[str, Any]], Any]] = {}

    def compile(self, source: str) -> Callable[[dict[str, Any]], Any]:
        """编译表达式字符串为可调用对象.

        Args:
            source: 表达式源代码字符串.

        Returns:
            callable(ctx) -> value 的函数.

        Raises:
            LexerError: 词法错误.
            ParseError: 语法错误.
            SemanticError: 语义错误.
        """
        # 缓存命中
        if source in self._cache:
            return self._cache[source]

        # 词法 → 语法 → 编译
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse()
        fn = self._compiler.compile(ast)

        self._cache[source] = fn
        return fn

    def evaluate(self, source: str, context: dict[str, Any] | None = None) -> Any:
        """编译并求值（便捷方法）.

        Args:
            source: 表达式源代码.
            context: 变量上下文 dict.

        Returns:
            求值结果.
        """
        fn = self.compile(source)
        return fn(context or {})

    def invalidate_cache(self, source: str | None = None):
        """清除缓存.

        Args:
            source: 如果指定，只清除该表达式的缓存；否则清除全部.
        """
        if source:
            self._cache.pop(source, None)
        else:
            self._cache.clear()
