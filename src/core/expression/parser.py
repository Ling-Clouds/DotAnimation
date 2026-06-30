"""语法分析器 — 递归下降，Token 流 → AST."""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Optional

from .lexer import Token, TokenType
from .errors import ParseError


class ASTNodeType(Enum):
    """AST 节点类型."""
    # 字面量
    NUMBER = auto()
    BOOLEAN = auto()
    NONE = auto()

    # 表达式
    BINARY_OP = auto()
    UNARY_OP = auto()
    CONDITIONAL = auto()  # if-else
    CALL = auto()
    IDENTIFIER = auto()
    ATTRIBUTE = auto()    # a.b
    SUBSCRIPT = auto()    # a[b]
    LIST = auto()


@dataclass
class ASTNode:
    """AST 节点."""
    type: ASTNodeType
    value: str = ""
    children: List["ASTNode"] = field(default_factory=list)
    line: int = 1
    col: int = 1

    # 便捷属性 (使访问更可读)
    @property
    def left(self) -> "ASTNode | None":
        return self.children[0] if len(self.children) > 0 else None

    @property
    def right(self) -> "ASTNode | None":
        return self.children[1] if len(self.children) > 1 else None

    @property
    def condition(self) -> "ASTNode | None":
        return self.children[0] if len(self.children) > 0 else None

    @property
    def then_expr(self) -> "ASTNode | None":
        return self.children[1] if len(self.children) > 1 else None

    @property
    def else_expr(self) -> "ASTNode | None":
        return self.children[2] if len(self.children) > 2 else None

    @property
    def callee(self) -> "ASTNode | None":
        return self.children[0] if len(self.children) > 0 else None

    @property
    def arguments(self) -> List["ASTNode"]:
        return self.children[1:] if len(self.children) > 0 else []

    def __repr__(self):
        return f"ASTNode({self.type.name}, '{self.value}', {len(self.children)} children)"


class Parser:
    """递归下降语法分析器.

    EBNF 语法:
      expression  := if_expr
      if_expr     := or_expr ("if" or_expr "else" if_expr)?
      or_expr     := and_expr ("or" and_expr)*
      and_expr    := not_expr ("and" not_expr)*
      not_expr    := "not" not_expr | comparison
      comparison  := sum_expr (("<" | ">" | "<=" | ">=" | "==" | "!=") sum_expr)*
      sum_expr    := term (("+" | "-") term)*
      term        := unary (("*" | "/" | "%" | "//") unary)*
      unary       := ("+" | "-") unary | power
      power       := atom ("**" unary)*
      atom        := NUMBER | "True" | "False" | "None"
                   | IDENTIFIER ("(" arguments ")")?
                   | IDENTIFIER
                   | "(" expression ")"
                   | "[" expression ("," expression)* "]"
                   | IDENTIFIER "." IDENTIFIER
                   | IDENTIFIER "[" expression "]"
    """

    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    def parse(self) -> ASTNode:
        """解析入口，返回 AST 根节点."""
        node = self._expression()
        if self._current().type != TokenType.EOF:
            t = self._current()
            raise ParseError(f"意外的 token: '{t.value}'", t.line, t.col)
        return node

    # ── 辅助方法 ──

    def _current(self) -> Token:
        return self.tokens[self.pos]

    def _advance(self) -> Token:
        t = self._current()
        self.pos += 1
        return t

    def _match(self, *types: TokenType) -> bool:
        return self._current().type in types

    def _consume(self, type_: TokenType, error_msg: str) -> Token:
        if self._match(type_):
            return self._advance()
        t = self._current()
        raise ParseError(error_msg, t.line, t.col)

    # ── 表达式 ──

    def _expression(self) -> ASTNode:
        return self._if_expr()

    def _if_expr(self) -> ASTNode:
        """conditional: or_expr ("if" or_expr "else" conditional)?"""
        node = self._or_expr()
        if self._match(TokenType.IF):
            self._advance()  # 跳过 if
            condition = self._or_expr()
            self._consume(TokenType.ELSE, "期望 'else'")
            else_expr = self._if_expr()  # 右结合
            return ASTNode(ASTNodeType.CONDITIONAL, "if",
                           [condition, node, else_expr],
                           condition.line, condition.col)
        return node

    def _or_expr(self) -> ASTNode:
        """or_expr: and_expr ("or" and_expr)*"""
        node = self._and_expr()
        while self._match(TokenType.OR):
            op = self._advance()
            right = self._and_expr()
            node = ASTNode(ASTNodeType.BINARY_OP, op.value, [node, right],
                           op.line, op.col)
        return node

    def _and_expr(self) -> ASTNode:
        """and_expr: not_expr ("and" not_expr)*"""
        node = self._not_expr()
        while self._match(TokenType.AND):
            op = self._advance()
            right = self._not_expr()
            node = ASTNode(ASTNodeType.BINARY_OP, op.value, [node, right],
                           op.line, op.col)
        return node

    def _not_expr(self) -> ASTNode:
        """not_expr: "not" not_expr | comparison"""
        if self._match(TokenType.NOT):
            op = self._advance()
            operand = self._not_expr()
            return ASTNode(ASTNodeType.UNARY_OP, op.value, [operand],
                           op.line, op.col)
        return self._comparison()

    def _comparison(self) -> ASTNode:
        """comparison: sum_expr (("<"|">"|"<="|">="|"=="|"!=") sum_expr)*"""
        node = self._sum_expr()
        while self._match(TokenType.LT, TokenType.GT, TokenType.LT_EQ,
                          TokenType.GT_EQ, TokenType.EQ_EQ, TokenType.NOT_EQ):
            op = self._advance()
            right = self._sum_expr()
            node = ASTNode(ASTNodeType.BINARY_OP, op.value, [node, right],
                           op.line, op.col)
        return node

    def _sum_expr(self) -> ASTNode:
        """sum_expr: term (("+" | "-") term)*"""
        node = self._term()
        while self._match(TokenType.PLUS, TokenType.MINUS):
            op = self._advance()
            right = self._term()
            node = ASTNode(ASTNodeType.BINARY_OP, op.value, [node, right],
                           op.line, op.col)
        return node

    def _term(self) -> ASTNode:
        """term: unary (("*" | "/" | "%" | "//") unary)*"""
        node = self._unary()
        while self._match(TokenType.STAR, TokenType.SLASH,
                          TokenType.PERCENT, TokenType.SLASH_SLASH):
            op = self._advance()
            right = self._unary()
            node = ASTNode(ASTNodeType.BINARY_OP, op.value, [node, right],
                           op.line, op.col)
        return node

    def _unary(self) -> ASTNode:
        """unary: ("+" | "-") unary | power"""
        if self._match(TokenType.PLUS, TokenType.MINUS):
            op = self._advance()
            operand = self._unary()
            return ASTNode(ASTNodeType.UNARY_OP, op.value, [operand],
                           op.line, op.col)
        return self._power()

    def _power(self) -> ASTNode:
        """power: atom ("**" unary)*   (右结合)"""
        node = self._atom()
        if self._match(TokenType.STAR_STAR):
            op = self._advance()
            right = self._unary()  # 右结合：对 ** 递归到 unary
            node = ASTNode(ASTNodeType.BINARY_OP, op.value, [node, right],
                           op.line, op.col)
        return node

    def _atom(self) -> ASTNode:
        """atom: 字面量、标识符、函数调用、括号、列表、属性访问、下标."""
        t = self._current()

        # 数字
        if t.type == TokenType.NUMBER:
            self._advance()
            node = ASTNode(ASTNodeType.NUMBER, t.value, [], t.line, t.col)
            return self._atom_suffix(node)

        # 布尔和 None
        if t.type == TokenType.TRUE:
            self._advance()
            node = ASTNode(ASTNodeType.BOOLEAN, "True", [], t.line, t.col)
            return self._atom_suffix(node)
        if t.type == TokenType.FALSE:
            self._advance()
            node = ASTNode(ASTNodeType.BOOLEAN, "False", [], t.line, t.col)
            return self._atom_suffix(node)
        if t.type == TokenType.NONE:
            self._advance()
            node = ASTNode(ASTNodeType.NONE, "None", [], t.line, t.col)
            return self._atom_suffix(node)

        # 括号分组
        if t.type == TokenType.LPAREN:
            self._advance()
            node = self._expression()
            self._consume(TokenType.RPAREN, "期望 ')'")
            return self._atom_suffix(node)

        # 列表 [a, b, c]
        if t.type == TokenType.LBRACKET:
            node = self._parse_list()
            return self._atom_suffix(node)

        # 标识符 / 函数调用
        if t.type == TokenType.IDENTIFIER:
            return self._parse_identifier_chain()

        raise ParseError(f"意外的 token: '{t.value}'", t.line, t.col)

    def _atom_suffix(self, node: ASTNode) -> ASTNode:
        """解析原子后的下标和属性访问后缀 (如 list[0].attr)."""
        while True:
            t = self._current()
            if t.type == TokenType.DOT:
                self._advance()
                attr = self._consume(TokenType.IDENTIFIER, "期望属性名")
                attr_node = ASTNode(ASTNodeType.IDENTIFIER, attr.value, [],
                                    attr.line, attr.col)
                node = ASTNode(ASTNodeType.ATTRIBUTE, ".", [node, attr_node],
                               node.line, node.col)
            elif t.type == TokenType.LBRACKET:
                self._advance()
                index = self._expression()
                self._consume(TokenType.RBRACKET, "期望 ']'")
                node = ASTNode(ASTNodeType.SUBSCRIPT, "[]", [node, index],
                               node.line, node.col)
            else:
                break
        return node

    def _parse_list(self) -> ASTNode:
        """解析列表字面量 [expr, expr, ...]"""
        lbracket = self._advance()  # [
        elements = []
        if not self._match(TokenType.RBRACKET):
            elements.append(self._expression())
            while self._match(TokenType.COMMA):
                self._advance()
                if self._match(TokenType.RBRACKET):
                    break  # 允许尾随逗号
                elements.append(self._expression())
        self._consume(TokenType.RBRACKET, "期望 ']'")
        return ASTNode(ASTNodeType.LIST, "list", elements,
                       lbracket.line, lbracket.col)

    def _parse_identifier_chain(self) -> ASTNode:
        """解析标识符、函数调用、属性访问、下标 链."""
        ident = self._advance()
        node = ASTNode(ASTNodeType.IDENTIFIER, ident.value, [],
                       ident.line, ident.col)

        while True:
            t = self._current()

            # 函数调用: ident(args)
            if t.type == TokenType.LPAREN:
                self._advance()
                args = []
                if not self._match(TokenType.RPAREN):
                    args.append(self._expression())
                    while self._match(TokenType.COMMA):
                        self._advance()
                        args.append(self._expression())
                self._consume(TokenType.RPAREN, "期望 ')'")
                node = ASTNode(ASTNodeType.CALL, node.value,
                               [node] + args, node.line, node.col)

            # 属性访问: ident.attr
            elif t.type == TokenType.DOT:
                self._advance()
                attr = self._consume(TokenType.IDENTIFIER, "期望属性名")
                attr_node = ASTNode(ASTNodeType.IDENTIFIER, attr.value, [],
                                    attr.line, attr.col)
                node = ASTNode(ASTNodeType.ATTRIBUTE, ".",
                               [node, attr_node], node.line, node.col)

            # 下标: ident[expr]
            elif t.type == TokenType.LBRACKET:
                self._advance()
                index = self._expression()
                self._consume(TokenType.RBRACKET, "期望 ']'")
                node = ASTNode(ASTNodeType.SUBSCRIPT, "[]",
                               [node, index], node.line, node.col)

            else:
                break

        return node
