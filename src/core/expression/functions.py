"""内置函数白名单."""

import math
import random as _random


# ── 纯数学函数 ──

def _sin(x): return math.sin(x)
def _cos(x): return math.cos(x)
def _tan(x): return math.tan(x)
def _asin(x): return math.asin(x)
def _acos(x): return math.acos(x)
def _atan(x): return math.atan(x)
def _atan2(y, x): return math.atan2(y, x)

def _sqrt(x): return math.sqrt(x)
def _exp(x): return math.exp(x)
def _log(x): return math.log(x)
def _log10(x): return math.log10(x)
def _log2(x): return math.log2(x)

def _abs(x): return abs(x)
def _floor(x): return math.floor(x)
def _ceil(x): return math.ceil(x)
def _round(x): return round(x)

def _sinh(x): return math.sinh(x)
def _cosh(x): return math.cosh(x)
def _tanh(x): return math.tanh(x)

# ── 工具函数 ──

def _clamp(x, a, b):
    """钳制 x 到 [a, b]."""
    return max(a, min(x, b))

def _lerp(a, b, t_):
    """线性插值 a + (b-a)*t."""
    return a + (b - a) * t_

def _smoothstep(a, b, t_):
    """三次平滑阶跃."""
    x = _clamp((t_ - a) / (b - a) if b != a else (0.0 if t_ < a else 1.0), 0.0, 1.0)
    return x * x * (3 - 2 * x)

def _inverse_lerp(a, b, v):
    """反线性插值."""
    if b == a:
        return 0.0
    return (v - a) / (b - a)

def _mod(x, n):
    """浮点取模."""
    if n == 0:
        return float("nan")
    return x % n

def _sign(x):
    """符号函数."""
    if x > 0:
        return 1.0
    if x < 0:
        return -1.0
    return 0.0

def _deg2rad(d):
    """度 → 弧度."""
    return math.radians(d)

def _rad2deg(r):
    """弧度 → 度."""
    return math.degrees(r)

# ── 随机 (基于种子，可复现) ──

# 简单的确定性伪随机 (xorshift 风格)
_SEED_STATE: dict[int, int] = {}

def _xorshift32(seed: int) -> float:
    """基于种子的确定性伪随机，输出 [0, 1).

    注意：每次调用会推进状态，所以同一表达式多次求值会得到不同结果。
    如需可复现的序列，使用 reset_seed_state() 重置。
    """
    state = _SEED_STATE.get(seed, seed if seed != 0 else 1)
    state ^= (state << 13) & 0xFFFFFFFF
    state ^= (state >> 17) & 0xFFFFFFFF
    state ^= (state << 5) & 0xFFFFFFFF
    state = state & 0xFFFFFFFF
    _SEED_STATE[seed] = state
    return state / 4294967296.0

def reset_seed_state():
    """重置所有随机种子状态（用于测试）. """
    _SEED_STATE.clear()


def _random(seed, a, b):
    """伪随机数 [a, b)."""
    return a + _xorshift32(int(seed)) * (b - a)


def _noise(seed, x):
    """一维值噪声，输出 [0, 1]."""
    n = int(seed * 127 + x * 311.7)
    return _xorshift32(n)


def _noise2d(seed, x, y):
    """二维值噪声，输出 [0, 1]."""
    n = int(seed * 127 + x * 311.7 + y * 269.5)
    return _xorshift32(n)


def _perlin(seed, x):
    """简化的一维 Perlin 噪声，输出 [-1, 1]."""
    # 基于值噪声的简单近似
    x0 = math.floor(x)
    x1 = x0 + 1
    t = x - x0
    # 平滑
    t = t * t * (3 - 2 * t)
    v0 = _noise(seed, x0) * 2 - 1
    v1 = _noise(seed, x1) * 2 - 1
    return v0 + (v1 - v0) * t


# ── 函数注册表 ──

BUILTIN_FUNCTIONS: dict[str, tuple[callable, int]] = {
    # (函数, 参数数量, -1 表示可变参数)
    "sin": (_sin, 1),
    "cos": (_cos, 1),
    "tan": (_tan, 1),
    "asin": (_asin, 1),
    "acos": (_acos, 1),
    "atan": (_atan, 1),
    "atan2": (_atan2, 2),
    "sqrt": (_sqrt, 1),
    "exp": (_exp, 1),
    "log": (_log, 1),
    "log10": (_log10, 1),
    "log2": (_log2, 1),
    "abs": (_abs, 1),
    "floor": (_floor, 1),
    "ceil": (_ceil, 1),
    "round": (_round, 1),
    "sinh": (_sinh, 1),
    "cosh": (_cosh, 1),
    "tanh": (_tanh, 1),
    "clamp": (_clamp, 3),
    "lerp": (_lerp, 3),
    "smoothstep": (_smoothstep, 3),
    "inverse_lerp": (_inverse_lerp, 3),
    "mod": (_mod, 2),
    "sign": (_sign, 1),
    "deg2rad": (_deg2rad, 1),
    "rad2deg": (_rad2deg, 1),
    "random": (_random, 3),
    "noise": (_noise, 2),
    "noise2d": (_noise2d, 3),
    "perlin": (_perlin, 2),
}


def get_function(name: str) -> tuple[callable, int] | None:
    """获取内置函数."""
    return BUILTIN_FUNCTIONS.get(name)
