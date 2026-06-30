"""表达式引擎单元测试."""

import math
import pytest

from src.core.expression import ExpressionEngine, Lexer, TokenType, Parser
from src.core.expression.errors import LexerError, ParseError, SemanticError


# ── Fixtures ──

@pytest.fixture
def engine():
    return ExpressionEngine()


# ── Lexer 测试 ──

class TestLexer:
    def test_numbers(self):
        tokens = Lexer("123 45.67 .5 1e10 2.5e-3").tokenize()
        values = [t.value for t in tokens if t.type == TokenType.NUMBER]
        assert values == ["123.0", "45.67", "0.5", "10000000000.0", "0.0025"]

    def test_identifiers(self):
        tokens = Lexer("x y2 _var foo_bar").tokenize()
        names = [t.value for t in tokens if t.type == TokenType.IDENTIFIER]
        assert names == ["x", "y2", "_var", "foo_bar"]

    def test_keywords(self):
        tokens = Lexer("if else elif and or not True False None").tokenize()
        types = [t.type for t in tokens if t.type != TokenType.EOF]
        assert types == [
            TokenType.IF, TokenType.ELSE, TokenType.ELIF,
            TokenType.AND, TokenType.OR, TokenType.NOT,
            TokenType.TRUE, TokenType.FALSE, TokenType.NONE,
        ]

    def test_operators(self):
        tokens = Lexer("+ - * / // % ** == != < > <= >=").tokenize()
        types = [t.type for t in tokens if t.type != TokenType.EOF]
        assert types == [
            TokenType.PLUS, TokenType.MINUS, TokenType.STAR, TokenType.SLASH,
            TokenType.SLASH_SLASH, TokenType.PERCENT, TokenType.STAR_STAR,
            TokenType.EQ_EQ, TokenType.NOT_EQ, TokenType.LT, TokenType.GT,
            TokenType.LT_EQ, TokenType.GT_EQ,
        ]

    def test_delimiters(self):
        tokens = Lexer("()[],.").tokenize()
        types = [t.type for t in tokens if t.type != TokenType.EOF]
        assert types == [
            TokenType.LPAREN, TokenType.RPAREN, TokenType.LBRACKET,
            TokenType.RBRACKET, TokenType.COMMA, TokenType.DOT,
        ]

    def test_comments(self):
        tokens = Lexer("1 + 2 # this is a comment\n3").tokenize()
        values = [t.value for t in tokens if t.type == TokenType.NUMBER]
        assert values == ["1.0", "2.0", "3.0"]

    def test_line_col(self):
        tokens = Lexer("a\nb").tokenize()
        assert tokens[0].line == 1
        assert tokens[1].line == 2  # b

    def test_invalid_character(self):
        with pytest.raises(LexerError):
            Lexer("1 @ 2").tokenize()


# ── Parser 测试 ──

class TestParser:
    def test_simple_expression(self):
        engine = ExpressionEngine()
        assert engine.evaluate("1 + 2 * 3") == 7.0

    def test_precedence(self):
        engine = ExpressionEngine()
        assert engine.evaluate("1 + 2 * 3") == 7.0
        assert engine.evaluate("(1 + 2) * 3") == 9.0
        assert engine.evaluate("2 ** 3 ** 2") == 512.0  # 右结合: 2^(3^2)

    def test_comparison(self):
        engine = ExpressionEngine()
        assert engine.evaluate("1 < 2") == True
        assert engine.evaluate("1 >= 2") == False
        assert engine.evaluate("1 == 1") == True
        assert engine.evaluate("1 != 2") == True

    def test_logical(self):
        engine = ExpressionEngine()
        assert engine.evaluate("True and False") == False
        assert engine.evaluate("True or False") == True
        assert engine.evaluate("not True") == False

    def test_conditional(self):
        engine = ExpressionEngine()
        assert engine.evaluate("1 if True else 0") == 1.0
        assert engine.evaluate("1 if False else 0") == 0.0

    def test_chain_conditional(self):
        engine = ExpressionEngine()
        expr = "0.0 if t < 1 else 1.0 if t < 3 else 2.0"
        assert engine.evaluate(expr, {"t": 0.5}) == 0.0
        assert engine.evaluate(expr, {"t": 2.0}) == 1.0
        assert engine.evaluate(expr, {"t": 5.0}) == 2.0

    def test_unary(self):
        engine = ExpressionEngine()
        assert engine.evaluate("-5") == -5.0
        assert engine.evaluate("+5") == 5.0
        assert engine.evaluate("--5") == 5.0

    def test_attribute_access(self):
        engine = ExpressionEngine()
        # a.b → ctx["a.b"]
        assert engine.evaluate("point_a.x", {"point_a.x": 42.0}) == 42.0

    def test_subscript(self):
        engine = ExpressionEngine()
        result = engine.evaluate("[1, 2, 3][1]")
        assert result == 2.0

    def test_parse_error(self):
        engine = ExpressionEngine()
        with pytest.raises(ParseError):
            engine.evaluate("1 +")
        with pytest.raises(ParseError):
            engine.evaluate("(1 + 2")


# ── Evaluator 测试 ──

class TestEvaluator:
    def test_safe_division(self, engine):
        import math
        result = engine.evaluate("1 / 0")
        assert math.isnan(result)

    def test_variable_resolution(self, engine):
        result = engine.evaluate("x + y", {"x": 10, "y": 20})
        assert result == 30.0

    def test_undefined_variable(self, engine):
        with pytest.raises(SemanticError):
            engine.evaluate("undefined_var + 1", {"t": 0})

    def test_complex_expression(self, engine):
        result = engine.evaluate("sin(t * pi / 5) * 100 + 50",
                                 {"t": 2.5, "pi": 3.1415926535})
        assert 140 < result < 160  # sin(pi/2)*100 + 50 = 150

    def test_cache(self, engine):
        fn1 = engine.compile("sin(t)")
        fn2 = engine.compile("sin(t)")
        assert fn1 is fn2  # 缓存命中

    def test_invalidate_cache(self, engine):
        fn1 = engine.compile("sin(t)")
        engine.invalidate_cache("sin(t)")
        fn2 = engine.compile("sin(t)")
        assert fn1 is not fn2  # 缓存已失效


# ── 内置函数测试 ──

class TestBuiltins:
    def test_trig(self, engine):
        assert engine.evaluate("sin(0)") == 0.0
        assert abs(engine.evaluate("cos(0)") - 1.0) < 1e-10
        assert abs(engine.evaluate("tan(0)") - 0.0) < 1e-10

    def test_math(self, engine):
        assert engine.evaluate("sqrt(4)") == 2.0
        assert engine.evaluate("abs(-5)") == 5.0
        assert engine.evaluate("floor(3.7)") == 3.0
        assert engine.evaluate("ceil(3.2)") == 4.0
        assert engine.evaluate("round(3.5)") == 4.0

    def test_clamp(self, engine):
        assert engine.evaluate("clamp(5, 0, 10)") == 5.0
        assert engine.evaluate("clamp(-1, 0, 10)") == 0.0
        assert engine.evaluate("clamp(15, 0, 10)") == 10.0

    def test_lerp(self, engine):
        assert engine.evaluate("lerp(0, 100, 0)") == 0.0
        assert engine.evaluate("lerp(0, 100, 1)") == 100.0
        assert engine.evaluate("lerp(0, 100, 0.5)") == 50.0

    def test_smoothstep(self, engine):
        assert engine.evaluate("smoothstep(0, 1, 0.5)") == 0.5
        assert engine.evaluate("smoothstep(0, 1, 0)") == 0.0
        assert engine.evaluate("smoothstep(0, 1, 1)") == 1.0

    def test_sign(self, engine):
        assert engine.evaluate("sign(5)") == 1.0
        assert engine.evaluate("sign(-3)") == -1.0
        assert engine.evaluate("sign(0)") == 0.0

    def test_mod(self, engine):
        assert engine.evaluate("mod(7, 3)") == 1.0

    def test_random_deterministic(self, engine):
        from src.core.expression.functions import reset_seed_state

        reset_seed_state()
        engine.invalidate_cache()
        r1 = engine.evaluate("random(42, 0, 100)")

        reset_seed_state()
        engine.invalidate_cache()
        r2 = engine.evaluate("random(42, 0, 100)")

        assert r1 == r2

    def test_noise(self, engine):
        r = engine.evaluate("noise(1, 3.14)")
        assert 0.0 <= r <= 1.0

    def test_undefined_function(self, engine):
        with pytest.raises(SemanticError):
            engine.evaluate("foo(1)")


# ── 编译缓存测试 ──

class TestCompileCache:
    def test_same_expr_shared(self, engine):
        """同一表达式共享编译结果."""
        fn1 = engine.compile("sin(t) + 1")
        fn2 = engine.compile("sin(t) + 1")
        assert fn1 is fn2

    def test_different_expr_separate(self, engine):
        """不同表达式不共享."""
        fn1 = engine.compile("sin(t)")
        fn2 = engine.compile("cos(t)")
        assert fn1 is not fn2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
