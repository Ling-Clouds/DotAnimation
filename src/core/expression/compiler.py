"""编译器 — AST → 可调用对象，含语义检查."""

from typing import Any, Callable

from .parser import ASTNode, ASTNodeType, Token, TokenType
from .errors import SemanticError, CompileError
from .functions import get_function


class Compiler:
    """将 AST 编译为可调用对象.

    编译后的对象接受一个 dict[str, float | int | bool] 作为变量上下文，
    返回 float 或 bool.
    """

    def __init__(self):
        self._builtins: dict[str, tuple[callable, int]] = {}
        self._init_builtins()

    def _init_builtins(self):
        """加载白名单函数."""
        from .functions import BUILTIN_FUNCTIONS
        self._builtins = dict(BUILTIN_FUNCTIONS)

    def compile(self, node: ASTNode) -> Callable[[dict[str, Any]], Any]:
        """编译 AST 节点，返回可调用对象.

        Args:
            node: AST 根节点.

        Returns:
            callable(ctx) -> value 的函数.
        """
        return self._compile_node(node)

    def _compile_node(self, node: ASTNode) -> Callable[[dict[str, Any]], Any]:
        """递归编译 AST 节点."""
        match node.type:
            case ASTNodeType.NUMBER:
                return self._compile_number(node)
            case ASTNodeType.BOOLEAN:
                return self._compile_boolean(node)
            case ASTNodeType.NONE:
                return self._compile_none(node)
            case ASTNodeType.IDENTIFIER:
                return self._compile_identifier(node)
            case ASTNodeType.BINARY_OP:
                return self._compile_binary(node)
            case ASTNodeType.UNARY_OP:
                return self._compile_unary(node)
            case ASTNodeType.CONDITIONAL:
                return self._compile_conditional(node)
            case ASTNodeType.CALL:
                return self._compile_call(node)
            case ASTNodeType.ATTRIBUTE:
                return self._compile_attribute(node)
            case ASTNodeType.SUBSCRIPT:
                return self._compile_subscript(node)
            case ASTNodeType.LIST:
                return self._compile_list(node)
            case _:
                raise CompileError(f"未知的 AST 节点类型: {node.type.name}",
                                   node.line, node.col)

    def _compile_number(self, node: ASTNode):
        val = float(node.value)
        return lambda ctx: val

    def _compile_boolean(self, node: ASTNode):
        val = node.value == "True"
        return lambda ctx: val

    def _compile_none(self, node: ASTNode):
        return lambda ctx: None

    def _compile_identifier(self, node: ASTNode):
        name = node.value
        line, col = node.line, node.col
        return lambda ctx: self._resolve_variable(ctx, name, line, col)

    def _resolve_variable(self, ctx: dict[str, Any], name: str, line: int, col: int):
        """解析变量引用."""
        if name in ctx:
            return ctx[name]
        raise SemanticError(
            f"未定义的变量: '{name}'。可用变量: {list(ctx.keys())}",
            line, col
        )

    def _compile_binary(self, node: ASTNode):
        left_fn = self._compile_node(node.left)
        right_fn = self._compile_node(node.right)
        op = node.value

        match op:
            case "+": return lambda ctx: left_fn(ctx) + right_fn(ctx)
            case "-": return lambda ctx: left_fn(ctx) - right_fn(ctx)
            case "*": return lambda ctx: left_fn(ctx) * right_fn(ctx)
            case "/": return lambda ctx: self._safe_div(left_fn(ctx), right_fn(ctx))
            case "//": return lambda ctx: self._safe_floor_div(left_fn(ctx), right_fn(ctx))
            case "%": return lambda ctx: self._safe_mod(left_fn(ctx), right_fn(ctx))
            case "**": return lambda ctx: left_fn(ctx) ** right_fn(ctx)
            case "<": return lambda ctx: left_fn(ctx) < right_fn(ctx)
            case ">": return lambda ctx: left_fn(ctx) > right_fn(ctx)
            case "<=": return lambda ctx: left_fn(ctx) <= right_fn(ctx)
            case ">=": return lambda ctx: left_fn(ctx) >= right_fn(ctx)
            case "==": return lambda ctx: left_fn(ctx) == right_fn(ctx)
            case "!=": return lambda ctx: left_fn(ctx) != right_fn(ctx)
            case "and": return lambda ctx: left_fn(ctx) and right_fn(ctx)
            case "or": return lambda ctx: left_fn(ctx) or right_fn(ctx)
            case _:
                raise CompileError(f"未知的二元运算符: '{op}'", node.line, node.col)

    def _compile_unary(self, node: ASTNode):
        operand_fn = self._compile_node(node.children[0])
        op = node.value

        match op:
            case "+": return lambda ctx: +operand_fn(ctx)
            case "-": return lambda ctx: -operand_fn(ctx)
            case "not": return lambda ctx: not operand_fn(ctx)
            case _:
                raise CompileError(f"未知的一元运算符: '{op}'", node.line, node.col)

    def _compile_conditional(self, node: ASTNode):
        cond_fn = self._compile_node(node.condition)
        then_fn = self._compile_node(node.then_expr)
        else_fn = self._compile_node(node.else_expr)
        return lambda ctx: then_fn(ctx) if cond_fn(ctx) else else_fn(ctx)

    def _compile_call(self, node: ASTNode):
        func_name = node.value
        func_info = get_function(func_name)
        if func_info is None:
            raise SemanticError(
                f"未定义的函数: '{func_name}'。可用函数: {list(self._builtins.keys())}",
                node.line, node.col
            )
        impl, expected_argc = func_info
        arg_fns = [self._compile_node(arg) for arg in node.arguments]

        if expected_argc != -1 and len(arg_fns) != expected_argc:
            raise SemanticError(
                f"函数 '{func_name}' 需要 {expected_argc} 个参数，但传入了 {len(arg_fns)} 个",
                node.line, node.col
            )

        return lambda ctx: impl(*(f(ctx) for f in arg_fns))

    def _compile_attribute(self, node: ASTNode):
        """编译属性访问 a.b.

        先尝试 ctx['a.b']，再尝试 ctx['a'].b.
        """
        left = node.children[0]
        attr_name = node.children[1].value
        line, col = node.line, node.col

        # 如果左侧是简单标识符，编译为首先尝试 "ident.attr" 作为 key
        if left.type == ASTNodeType.IDENTIFIER:
            full_key = f"{left.value}.{attr_name}"
            left_fn = self._compile_node(left)
            def _attr_fn(ctx):
                if full_key in ctx:
                    return ctx[full_key]
                obj = left_fn(ctx)
                if isinstance(obj, dict):
                    return obj.get(attr_name)
                raise SemanticError(f"无法解析属性: '{full_key}'", line, col)
            return _attr_fn

        # 非标识符（如函数调用返回值）.attr
        obj_fn = self._compile_node(left)
        def _attr_fn2(ctx):
            obj = obj_fn(ctx)
            if isinstance(obj, dict):
                return obj.get(attr_name)
            raise SemanticError(f"无法访问 '{obj}.{attr_name}'", line, col)
        return _attr_fn2

    def _compile_subscript(self, node: ASTNode):
        """编译下标 a[b]."""
        obj_fn = self._compile_node(node.children[0])
        index_fn = self._compile_node(node.children[1])
        def _subscript(ctx):
            obj = obj_fn(ctx)
            idx = index_fn(ctx)
            # 对 list 自动将 float 转为 int
            if isinstance(obj, list) and isinstance(idx, float):
                idx = int(idx)
            return obj[idx]
        return _subscript

    def _compile_list(self, node: ASTNode):
        """编译列表 [a, b, ...]."""
        elem_fns = [self._compile_node(e) for e in node.children]
        return lambda ctx: [f(ctx) for f in elem_fns]

    # ── 安全运算 ──

    @staticmethod
    def _safe_div(a, b):
        if b == 0:
            return float("nan")
        return a / b

    @staticmethod
    def _safe_floor_div(a, b):
        if b == 0:
            return float("nan")
        return a // b

    @staticmethod
    def _safe_mod(a, b):
        if b == 0:
            return float("nan")
        return a % b
