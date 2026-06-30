"""词法分析器 — 将表达式字符串转换为 Token 流."""

from dataclasses import dataclass
from enum import Enum, auto
from typing import List

from .errors import LexerError


class TokenType(Enum):
    """Token 类型枚举."""

    # 字面量
    NUMBER = auto()
    IDENTIFIER = auto()

    # 关键字
    IF = auto()
    ELSE = auto()
    ELIF = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    TRUE = auto()
    FALSE = auto()
    NONE = auto()

    # 运算符
    PLUS = auto()        # +
    MINUS = auto()       # -
    STAR = auto()        # *
    SLASH = auto()       # /
    SLASH_SLASH = auto() # //
    PERCENT = auto()     # %
    STAR_STAR = auto()   # **
    EQ_EQ = auto()       # ==
    NOT_EQ = auto()      # !=
    LT = auto()          # <
    GT = auto()          # >
    LT_EQ = auto()       # <=
    GT_EQ = auto()       # >=

    # 分隔符
    LPAREN = auto()      # (
    RPAREN = auto()      # )
    LBRACKET = auto()    # [
    RBRACKET = auto()    # ]
    COMMA = auto()       # ,
    DOT = auto()         # .

    EOF = auto()


@dataclass
class Token:
    """词法单元."""
    type: TokenType
    value: str
    line: int = 1
    col: int = 1

    def __repr__(self):
        return f"Token({self.type.name}, '{self.value}', {self.line}:{self.col})"


_KEYWORDS = {
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "elif": TokenType.ELIF,
    "and": TokenType.AND,
    "or": TokenType.OR,
    "not": TokenType.NOT,
    "True": TokenType.TRUE,
    "False": TokenType.FALSE,
    "None": TokenType.NONE,
}


class Lexer:
    """手写词法分析器."""

    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 1
        self.tokens: List[Token] = []

    def tokenize(self) -> List[Token]:
        """执行词法分析，返回 Token 列表."""
        self.tokens = []
        self.pos = 0
        self.line = 1
        self.col = 1

        while self.pos < len(self.source):
            ch = self.source[self.pos]

            # 空白
            if ch in " \t\r":
                self._advance()
                continue

            # 换行
            if ch == "\n":
                self.line += 1
                self.col = 0
                self._advance()
                continue

            # 注释 (# 到行尾)
            if ch == "#":
                self._skip_comment()
                continue

            # 数字 (包括 .5 这种以小数点开头的)
            if ch.isdigit() or (ch == "." and len(self.source) > self.pos + 1
                                and self.source[self.pos + 1].isdigit()):
                self.tokens.append(self._read_number())
                continue

            # 标识符 / 关键字
            if ch.isalpha() or ch == "_":
                self.tokens.append(self._read_identifier())
                continue

            # 运算符和分隔符
            token = self._read_operator_or_delimiter()
            if token:
                self.tokens.append(token)
                continue

            raise LexerError(f"不支持的字符: '{ch}'", self.line, self.col)

        self.tokens.append(Token(TokenType.EOF, "", self.line, self.col))
        return self.tokens

    def _advance(self) -> str:
        """前进一个字符并返回."""
        ch = self.source[self.pos]
        self.pos += 1
        self.col += 1
        return ch

    def _peek(self, offset: int = 0) -> str:
        """查看前方字符但不前进."""
        idx = self.pos + offset
        return self.source[idx] if idx < len(self.source) else ""

    def _skip_comment(self):
        """跳过注释到行尾."""
        while self.pos < len(self.source) and self.source[self.pos] != "\n":
            self._advance()

    def _read_number(self) -> Token:
        """读取数字 Token."""
        line, col = self.line, self.col
        num_str = ""

        # 整数部分
        while self.pos < len(self.source) and self.source[self.pos].isdigit():
            num_str += self._advance()

        # 小数部分
        if self.pos < len(self.source) and self.source[self.pos] == ".":
            if self._peek(1).isdigit():
                num_str += self._advance()  # .
                while self.pos < len(self.source) and self.source[self.pos].isdigit():
                    num_str += self._advance()

        # 指数部分
        if self.pos < len(self.source) and self.source[self.pos] in "eE":
            next_ch = self._peek(1)
            if next_ch.isdigit() or next_ch in "+-":
                num_str += self._advance()  # e/E
                if self.pos < len(self.source) and self.source[self.pos] in "+-":
                    num_str += self._advance()
                while self.pos < len(self.source) and self.source[self.pos].isdigit():
                    num_str += self._advance()

        try:
            value = float(num_str)
        except ValueError:
            raise LexerError(f"无效的数字: '{num_str}'", line, col)

        return Token(TokenType.NUMBER, str(value), line, col)

    def _read_identifier(self) -> Token:
        """读取标识符或关键字 Token."""
        line, col = self.line, self.col
        ident = ""

        while self.pos < len(self.source) and (
            self.source[self.pos].isalnum() or self.source[self.pos] == "_"
        ):
            ident += self._advance()

        # 检查是否为关键字
        token_type = _KEYWORDS.get(ident, TokenType.IDENTIFIER)
        return Token(token_type, ident, line, col)

    def _read_operator_or_delimiter(self) -> Token | None:
        """读取运算符或分隔符."""
        line, col = self.line, self.col
        ch = self.source[self.pos]

        # 两字符运算符
        if ch == "*" and self._peek(1) == "*":
            self._advance(); self._advance()
            return Token(TokenType.STAR_STAR, "**", line, col)
        if ch == "/" and self._peek(1) == "/":
            self._advance(); self._advance()
            return Token(TokenType.SLASH_SLASH, "//", line, col)
        if ch == "=" and self._peek(1) == "=":
            self._advance(); self._advance()
            return Token(TokenType.EQ_EQ, "==", line, col)
        if ch == "!" and self._peek(1) == "=":
            self._advance(); self._advance()
            return Token(TokenType.NOT_EQ, "!=", line, col)
        if ch == "<" and self._peek(1) == "=":
            self._advance(); self._advance()
            return Token(TokenType.LT_EQ, "<=", line, col)
        if ch == ">" and self._peek(1) == "=":
            self._advance(); self._advance()
            return Token(TokenType.GT_EQ, ">=", line, col)

        # 单字符
        single_map = {
            "+": TokenType.PLUS,
            "-": TokenType.MINUS,
            "*": TokenType.STAR,
            "/": TokenType.SLASH,
            "%": TokenType.PERCENT,
            "<": TokenType.LT,
            ">": TokenType.GT,
            "(": TokenType.LPAREN,
            ")": TokenType.RPAREN,
            "[": TokenType.LBRACKET,
            "]": TokenType.RBRACKET,
            ",": TokenType.COMMA,
            ".": TokenType.DOT,
        }

        if ch in single_map:
            self._advance()
            return Token(single_map[ch], ch, line, col)

        return None
