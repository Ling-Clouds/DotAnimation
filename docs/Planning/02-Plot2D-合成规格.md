# 合成类型：2D Plot — 详细规格

> 版本：v0.2（草案） | 最后更新：2026-06-30

---

## 1. 概述

### 1.1 定位

2D Plot 合成是项目的第一个子合成类型。对标 Desmos / GeoGebra，用户在数学坐标空间中绘制曲线和点，所有位置由数学表达式决定，通过关键帧和表达式驱动动画。

### 1.2 核心特征

- **数学坐标系**：合成定义 `x_range` 和 `y_range`（数学坐标范围），渲染时自动映射到屏幕像素
- **自动图层**：新建合成时自动创建背景层、网格层、坐标轴层
- **曲线通过弹出窗口创建**：创建时设置方程类型和参数，创建后可在属性面板中修改
- **坐标变量**：`x` 和 `y` 是合成空间中的数学坐标，可在表达式中使用

### 1.3 典型用例

| 场景 | 实现 |
|------|------|
| 圆上运动的点 | 参数曲线 `x=cos(s), y=sin(s)`（静态形状），`trim_end` 动画 + 圆形 `head_shape` |
| 旋转的圆（变形曲线） | 参数曲线 `x=cos(s+t), y=sin(s+t)`，`s` 定形状、`t` 驱动旋转 |
| 正弦波生长 | 显式曲线 `y=sin(x)`，`trim_end` 从 0→1 |
| 水平漂移的正弦波 | 显式曲线 `y=sin(x+t)`，曲线形状自身随时间平移 |
| 利萨如曲线对比 | 两条参数曲线，各自 `trim_end` 动画 |
| 自由粒子运动 | 点 A `x=cos(t), y=sin(2t)`，带尾迹 |

---

## 2. 坐标系

### 2.1 数学坐标 → 屏幕坐标

```
屏幕像素坐标 = f(数学坐标, 视口设置)

给定数学坐标 (mx, my):
  sx = (mx - x_range[0]) / (x_range[1] - x_range[0]) * comp_width
  sy = (y_range[1] - my) / (y_range[1] - y_range[0]) * comp_height

注意：sy 计算中 y_range[1] - my，因为屏幕 Y 轴向下而数学 Y 轴向上。
```

### 2.2 视口设置

```yaml
viewport:
  x_range: [-10.0, 10.0]        # 数学 X 轴显示范围
  y_range: [-10.0, 10.0]        # 数学 Y 轴显示范围
  lock_aspect_ratio: true       # 锁定宽高比（true 时 y_range 自动适配）
  grid_spacing_x: 1.0           # X 方向网格间距（数学单位）
  grid_spacing_y: 1.0           # Y 方向网格间距
```

> `x_range` 和 `y_range` 可通过关键帧或表达式动态变化（实现缩放/平移动画）。

---

## 3. 图层结构

### 3.1 自动创建的图层

新建 2D Plot 合成时，以下三个图层自动创建且不可删除（可隐藏）：

| 图层 | 类型 | 说明 |
|------|------|------|
| 背景 | `background` | 基础背景图层（纯色/渐变），默认黑色 |
| 网格 | `plot_grid` | 坐标网格 + 刻度标记 |
| 坐标轴 | `plot_axes` | X 轴 + Y 轴 + 箭头 + 原点标签 |

### 3.2 用户可创建的图层

| 图层 | 类型 | 说明 |
|------|------|------|
| 2D 曲线 | `plot_curve` | 参数方程或显式函数定义的曲线 |
| 点 | `plot_point` | 自由运动的点 |
| *（继承自基础图层）* | | |
| 形状 | `shape` | 矩形/椭圆/直线等 |
| 文字 | `text` | 标注、标题、公式 |
| 组 | `group` | 图层编组 |

### 3.3 图层详细参数

#### 背景图层（自动）

```yaml
type: background                  # 复用基础图层系统的 background
enabled: true
bg_type: solid | gradient
solid_color: [0, 0, 0]
# ... 其余同基础背景图层（见 01-基础图层系统.md §3.1）
```

#### 网格图层（自动）

```yaml
type: plot_grid
enabled: true
show_grid: true                 # 显示网格线
show_ticks: true                # 显示刻度标记
show_tick_labels: true          # 显示刻度数字
grid_color: [0.2, 0.2, 0.2]
grid_line_width: 0.5
tick_length: 0.15               # 刻度线长度（数学单位）
tick_color: [0.4, 0.4, 0.4]
tick_font_size: 10
sub_grid_enabled: true          # 次网格线
sub_grid_divisions: 5           # 每个主格分为几个次格
sub_grid_color: [0.15, 0.15, 0.15]
```

#### 坐标轴图层（自动）

```yaml
type: plot_axes
enabled: true
axis_color: [1.0, 1.0, 1.0]
axis_width: 1.5
show_arrows: true               # 轴末端箭头
arrow_size: 0.3                 # 箭头大小（数学单位）
show_labels: true               # "x" / "y" 轴标签
label_font_size: 14
label_offset: 0.5               # 标签距箭头距离
show_origin_label: true         # 原点 "O" 标签
origin_label_offset: [0.3, -0.3]
```

#### 2D 曲线图层

用户通过弹出窗口创建。创建后可随时在属性面板中编辑。

> **关键概念：曲线参数 ≠ 时间轴时间**
> 
> 曲线形状由方程 + 参数范围决定，与时间轴无关。时间轴的 `t` 是全局变量（秒），曲线参数 `s` 是图层级变量，仅用于采样曲线形状。
> 
> - 显式函数 `y = f(x)`：自变量 `x` 在 `[x_start, x_end]` 范围内采样 → 得到曲线形状
> - 参数方程 `x(s), y(s)`：参数 `s` 在 `[s_start, s_end]` 范围内采样 → 得到曲线形状
> 
> 要让曲线动起来，需要给 `trim_start` / `trim_end` 等属性加关键帧或绑定表达式（使用全局 `t`）。

**创建弹出窗口内容：**
```
┌──────────────────────────────────┐
│  新建 2D 曲线                     │
│                                   │
│  名称: [2D曲线1              ]  │
│  类型: ○ 参数方程  ● 显式函数      │
│                                   │
│  —— 显式函数 ——                   │
│  y = [sin(x)                  ]   │
│  x 范围: [-10.0  ] 到 [10.0  ]    │  ← 独立控件，不在表达式中
│                                   │
│  —— 参数方程 ——                   │
│  x(s) = [cos(s)              ]    │  ← s 是曲线参数，不是时间 t
│  y(s) = [sin(s)              ]    │
│  s 范围: [0.0   ] 到 [6.283 ]    │  ← 独立控件
│                                   │
│  初始颜色: [■ #FF6600]            │
│                                   │
│        [取消]  [创建]             │
└──────────────────────────────────┘
```

> `x 范围` / `s 范围` 是独立于表达式输入框的数值控件，不在表达式中出现。这确保了表达式语法干净（没有隐式变量），同时参数范围一目了然。

**完整属性：**

```yaml
type: plot_curve
enabled: true
curve_type: explicit | parametric

# === 显式函数模式 y = f(x) ===
explicit_eq: "sin(x)"           # y = f(x)，x 在下方指定的范围内采样
explicit_x_start: -10.0         # ┐ 独立控件：x 取值范围
explicit_x_end: 10.0            # ┘

# === 参数方程模式 x = x(s), y = y(s) ===
# 注意：s 是曲线参数，与时间轴时间 t 完全不同
param_x: "cos(s)"               # x(s)，s 为曲线参数
param_y: "sin(s)"               # y(s)
param_s_start: 0.0              # ┐ 独立控件：s 取值范围
param_s_end: 6.283185           # ┘

# === 修剪（Trim Paths） ===
# 用全局时间 t 驱动，实现动画
trim_start: 0.0
trim_end: 1.0
trim_offset: 0.0

# === 线体 ===
curve_color: [1.0, 0.4, 0.0, 1.0]
curve_width: 2.0
curve_opacity: 1.0
curve_style: solid | dashed | dotted
dash_pattern: [8, 4]

# === 头部形状（trim_end 端点） ===
head_shape: none | arrow | circle | square | diamond
head_size: 12.0
head_color: [1.0, 0.4, 0.0, 1.0]
head_fill: true
head_fill_color: [1.0, 0.4, 0.0, 1.0]
head_line_width: 1.5
head_rotation: 0.0

# === 尾部形状（trim_start 端点） ===
tail_shape: none | arrow | circle | square | diamond
tail_size: 12.0
tail_color: [1.0, 0.4, 0.0, 1.0]
tail_fill: true
tail_fill_color: [1.0, 0.4, 0.0, 1.0]
tail_line_width: 1.5
tail_rotation: 0.0
```

#### 点图层

用户通过弹出窗口创建。点是自由运动的，不绑定任何曲线。点在曲线上的运动由曲线的 trim 动画 + head_shape 实现。

点的运动有两种模式：**表达式模式**（默认）和 **ODE 模式**（微分方程驱动，为未来粒子系统做准备）。

**创建弹出窗口内容：**
```
┌──────────────────────────────┐
│  新建点                       │
│                               │
│  名称: [点A               ]   │
│                               │
│  运动模式: ○ 表达式  ● ODE    │
│                               │
│  —— 表达式模式 ——              │
│  x(t) = [cos(t)           ]   │
│  y(t) = [sin(t)           ]   │
│                               │
│  —— ODE 模式 ——               │
│  d²x/dt² = [-x/(x²+y²)^1.5]  │  ← 加速度方程
│  d²y/dt² = [-y/(x²+y²)^1.5]  │
│  初速度 vx₀: [0.0] vy₀: [1.0]│
│                               │
│  初始颜色: [■ #FF0000]        │
│  形状: [● 圆形           ▾]  │
│                               │
│        [取消]  [创建]         │
└──────────────────────────────┘
```

**完整属性：**

```yaml
type: plot_point
enabled: true
point_count: 1
points:
  - name: "点A"

    # === 运动模式 ===
    motion_mode: expression | ode

    # === 表达式模式（motion_mode = expression） ===
    x_expr: "cos(t)"            # x(t)，使用全局变量 t
    y_expr: "sin(t)"

    # === ODE 模式（motion_mode = ode） ===
    # 位置由微分方程积分得到。x_expr/y_expr 在 t=0 时的值作为初始位置。
    # 可用的 ODE 变量：x, y（当前位置）, vx, vy（当前速度）, t（时间）
    ode_d2x_dt2: "-x / (x**2 + y**2)**1.5"    # d²x/dt² = f(x,y,vx,vy,t)
    ode_d2y_dt2: "-y / (x**2 + y**2)**1.5"
    ode_vx0: 0.0                # 初始速度 X
    ode_vy0: 1.0                # 初始速度 Y
    ode_integrator: rk4 | verlet  # 数值积分方法
    ode_sub_steps: 4            # 每帧的子步数（提高精度）

    # === 视觉 ===
    point_size: 8.0
    point_color: [1.0, 0.0, 0.0, 1.0]
    point_opacity: 1.0
    point_shape: circle | square | triangle | diamond
    point_label: "A"
    show_label: true
    label_offset: [0.3, 0.3]

    # === 尾迹 ===
    trail_enabled: true
    trail_length: 5.0
    trail_color: [1.0, 0.0, 0.0]
    trail_width: 1.0
    trail_opacity: 0.5
    trail_fade: true
```

---

### 3.4 ODE 模式详解

#### 设计思路

对标物理引擎中的刚体/粒子：用户只定义**加速度**（`d²x/dt²`），速度和位置由积分器自动推算。这种形式天然匹配牛顿力学 `F = ma`，未来拓展到粒子系统时无需改变接口。

#### 状态变量

ODE 模式下，每个点维护一个 4 维状态向量：

```
state = [x, y, vx, vy]
        位置    速度
```

每帧从 `t` 积分到 `t + dt`（`dt = 1/fps`），更新状态。

#### ODE 方程规范

- 只允许最高二阶导数（`d²x/dt² = ...`, `d²y/dt² = ...`）
- 如果用户需要的是一阶系统（如 `dx/dt = -k*x`），改写为 `d²x/dt² = -k * vx`
- ODE 表达式中可用的变量：

| 变量 | 含义 |
|------|------|
| `x`, `y` | 当前位置 |
| `vx`, `vy` | 当前速度 |
| `t` | 当前时间 |
| + 全部全局变量 | `pi`, `e`, `frame`, `fps`... |

#### 初值

| 属性 | 来源 |
|------|------|
| 初始位置 `x₀, y₀` | `x_expr` / `y_expr` 在 `t=0` 时的值（或关键帧的首帧值） |
| 初始速度 `vx₀, vy₀` | `ode_vx0` / `ode_vy0`（默认 0） |

#### 数值积分

```
每帧的积分过程（以 rk4 + sub_steps=4 为例）：
  dt = 1/fps / sub_steps
  for i in range(sub_steps):
      state = rk4_step(state, t + i*dt, dt)

rk4_step([x,y,vx,vy], t, dt):
  # 计算四个阶段的加速度
  k1vx = eval(ode_d2x_dt2, x,       y,       vx,       vy,       t)
  k1vy = eval(ode_d2y_dt2, x,       y,       vx,       vy,       t)
  
  k2vx = eval(ode_d2x_dt2, x+vx*dt/2, y+vy*dt/2, vx+k1vx*dt/2, vy+k1vy*dt/2, t+dt/2)
  k2vy = eval(ode_d2y_dt2, x+vx*dt/2, y+vy*dt/2, vx+k1vx*dt/2, vy+k1vy*dt/2, t+dt/2)
  
  # ... k3, k4 同理
  
  x_new  = x  + (vx + (k1vx + k2vx + k3vx)*dt/6) * dt  # 或标准 RK4 对二阶 ODE 的公式
  y_new  = y  + ...
  vx_new = vx + (k1vx + 2*k2vx + 2*k3vx + k4vx) * dt / 6
  vy_new = vy + ...
```

> 对于纯物理模拟（能量应守恒的场景），可选 `verlet` 方法（Velocity Verlet），它是对哈密顿系统的辛积分，长期能量漂移更小。

#### 积分器选择

| 积分器 | 适用场景 | 精度 | 特点 |
|--------|---------|------|------|
| `rk4` | 通用（默认） | O(dt⁴) | 经典方法，适应性强 |
| `verlet` | 物理模拟 | O(dt²) | 辛积分，能量守恒好 |

#### 与关键帧/表达式的交互

- ODE 模式下，`x_expr` / `y_expr` **仅用于确定初始位置**，不参与逐帧计算
- 如果用户既设置了 ODE 又给 `x` 打了关键帧 → 关键帧仅首帧生效（作为 x₀），其余帧由积分器决定
- 切换回表达式模式时，保留 ODE 方程（可在以后切回去）

#### 未来粒子系统对接

ODE 模式的设计故意与粒子系统保持一致的接口：

```
粒子系统 = 大量共享同一组 ODE 方程的点
         + 每个粒子独立的初始状态 [x₀, y₀, vx₀, vy₀]
         + 生命周期（发射/消亡/碰撞）
```

当前单点的 ODE 模式可以看作"只有一个粒子的粒子系统"。未来加粒子系统时，ODE 方程格式和积分器直接复用。

---

## 4. 变量作用域

### 4.1 全局变量（所有合成、所有表达式中可用）

| 变量 | 类型 | 含义 |
|------|------|------|
| `t` | `float` | 当前合成时间（秒） |
| `frame` | `int` | 当前帧序号 |
| `fps` | `float` | 帧率 |
| `duration` | `float` | 当前合成总时长（秒） |
| `pi` | `float` | 圆周率 |
| `e` | `float` | 自然常数 |

### 4.2 合成级变量（2D Plot 合成内可用）

| 变量 | 类型 | 含义 |
|------|------|------|
| `x` | `float` | 当前数学 X 坐标。在曲线（显式模式）的 `explicit_eq` 中为采样自变量；在点层的表达式中为该点的当前 X |
| `y` | `float` | 当前数学 Y 坐标。在曲线（显式模式）的 `explicit_eq` 中为 `f(x)` 的结果；在点层的表达式中为该点的当前 Y |
| `x_min`, `x_max` | `float` | 视口 X 范围（只读） |
| `y_min`, `y_max` | `float` | 视口 Y 范围（只读） |

### 4.3 图层级变量（特定图层类型内可用）

| 变量 | 可用图层 | 含义 |
|------|---------|------|
| `s` | `plot_curve` (parametric) | 曲线参数方程中的参数，在 `[s_start, s_end]` 范围内采样。**与时间 `t` 完全独立** |
| `l` | `plot_curve` | 曲线归一化位置参数，`0`=曲线起点，`1`=曲线终点。在曲线属性的表达式中可用（如让颜色随位置渐变） |
| `x`, `y` | `plot_point` (expression) | 该点当前的数学坐标 |
| `x`, `y`, `vx`, `vy` | `plot_point` (ode) | 当前位置和速度，在 `ode_d2x_dt2` / `ode_d2y_dt2` 表达式中可用 |

### 4.4 作用域规则

```
表达式求值时的变量查找顺序：
1. 图层级变量（如 s, l）
2. 合成级变量（如 x, y, x_min, x_max）
3. 全局变量（如 t, frame, pi）
4. 用户自定义变量（在表达式面板中定义的常量）
5. 跨图层引用（如 `point_a.x`，通过 `var_name.property` 语法）
```

### 4.5 各图层类型的表达式上下文

| 图层类型 | 可用变量 | 典型表达式示例 |
|---------|---------|--------------|
| `plot_curve` (explicit) | `x`（采样自变量）+ 全局 `t` | `explicit_eq = "sin(x + t)"` — 漂移的正弦波 |
| `plot_curve` (parametric) | `s`（曲线参数）+ 全局 `t` | `param_x = "cos(s + t)"` — 旋转的圆 |
| `plot_curve` (任意属性) | `l`（归一化位置）+ 全局 `t` | `head_size = 8 + 4*sin(l*2*pi + t)` — 头部大小随时间脉动 |
| `plot_point` | 该点的 `x`, `y` + 全局 `t` | `trail_color_r = clamp(x/10, 0, 1)` |

### 4.6 颜色属性与表达式

颜色属性（如 `curve_color`、`point_color`、`trail_color`）存储为 **RGB 三通道数组** `[R, G, B]`，范围 `[0, 1]`。**不透明度是独立属性**（如 `curve_opacity`），不在颜色数组内。

**统一命名约定**：所有图层的颜色属性遵循相同的命名模式：

```
{prefix}_color     → RGB 数组 [R, G, B]（内部存储）
{prefix}_color_r   → Red 通道表达式  (float, 0-1)
{prefix}_color_g   → Green 通道表达式 (float, 0-1)
{prefix}_color_b   → Blue 通道表达式  (float, 0-1)
{prefix}_opacity   → 不透明度         (float, 0-1，独立属性)
```

属性面板中颜色展开为三个通道子属性，各自可加关键帧和表达式：

```
curve_color
  ├── R (红)   可动画
  ├── G (绿)   可动画
  └── B (蓝)   可动画
curve_opacity   可动画（独立）
```

**关键帧插值**：每个 RGB 通道独立按关键帧的插值模式进行，不透明度另有自己的关键帧轨道。

**表达式示例：**

```python
# === 随位置变化（使用曲线层的 l 变量）===

# 彩虹渐变：色相沿曲线从 0° (红) 到 360°
curve_color_r = 0.5 + 0.5 * sin(l * 2*pi)           # R 随位置振荡
curve_color_g = 0.5 + 0.5 * sin(l * 2*pi + 2.094)   # G 相位偏移 120°
curve_color_b = 0.5 + 0.5 * sin(l * 2*pi + 4.189)   # B 相位偏移 240°

# 端点红色渐变：头部红色，尾部蓝色
head_fill_color_r = lerp(0.0, 1.0, l)                # 或用 trim_end 位置的 l
head_fill_color_b = lerp(1.0, 0.0, l)

# === 随时间变化 ===

# 颜色随时间周期性变化（4 秒一个循环）
point_color_r = 0.5 + 0.5 * sin(t * pi/2)
point_color_g = 0.5 + 0.5 * sin(t * pi/2 + 2.094)
point_color_b = 0.5 + 0.5 * sin(t * pi/2 + 4.189)

# 透明度随帧数淡入（前 2 秒）
curve_opacity = clamp(t / 2.0, 0.0, 1.0)

# === 位置 + 时间组合 ===

# 点的颜色随 X 坐标和时间的组合变化
point_color_r = 0.5 + 0.5 * sin(x / 3.0 + t)
point_color_g = 0.5 + 0.5 * cos(y / 3.0 + t)
point_color_b = 0.5

# === 分段颜色 ===

# 根据点的速度切换颜色（ODE 模式下）
point_color_r = 1.0 if (vx**2 + vy**2) > 4.0 else 0.2  # 高速=红，低速=暗红
```

---

## 5. 坐标映射

### 5.1 核心函数

```python
def math_to_screen(mx: float, my: float, 
                   comp_w: int, comp_h: int,
                   x_range: tuple[float, float],
                   y_range: tuple[float, float]) -> tuple[float, float]:
    """数学坐标 → 屏幕像素坐标"""
    sx = (mx - x_range[0]) / (x_range[1] - x_range[0]) * comp_w
    sy = (y_range[1] - my) / (y_range[1] - y_range[0]) * comp_h
    return sx, sy

def screen_to_math(sx: float, sy: float, ...) -> tuple[float, float]:
    """屏幕像素坐标 → 数学坐标（用于鼠标拾取等）"""
    mx = x_range[0] + sx / comp_w * (x_range[1] - x_range[0])
    my = y_range[1] - sy / comp_h * (y_range[1] - y_range[0])
    return mx, my
```

### 5.2 宽高比锁定

当 `lock_aspect_ratio = true` 时，调整 `x_range` 会自适应 `y_range`（或反之），保证数学坐标中的圆形在屏幕上也是圆形。

```
实际 y_range = y_range 或根据 (x_range_span / comp_w * comp_h) 推算
```

---

## 6. 曲线采样与渲染

### 6.1 显式函数 `y = f(x)`

```
1. 在 [explicit_x_start, explicit_x_end] 内均匀采样 N 个 x
2. 对每个 x 计算 y = f(x)（表达式求值，上下文注入 x 和全局 t）
3. 过滤：丢弃 y 超出 y_range 或 NaN/inf 的采样点
4. math_to_screen 转换所有采样点
5. 按 trim_start/trim_end/trim_offset 截取线段
6. 渲染线段 + 头尾形状
```

### 6.2 参数方程 `x = x(s), y = y(s)`

```
1. 在 [param_s_start, param_s_end] 内均匀采样 N 个 s 值
2. 对每个 s 计算 x(s), y(s)（表达式求值，上下文注入 s 和全局 t）
3. 其他同显式函数步骤 3-6
```

> **关于 `s` 和 `t` 的关系**：
> 
> - `s` 是曲线参数，在 `[s_start, s_end]` 范围内逐点采样，决定曲线的"形状"
> - `t` 是当前合成时间，在所有表达式中始终可用
> - 两者可以单独使用，也可以组合使用：
> 
> ```python
> # 静态曲线：只用 s，形状不随时间变化
> param_x = "cos(s)"
> param_y = "sin(s)"
> 
> # 变形曲线：s 和 t 组合，形状随时间动态变化
> param_x = "cos(s + t)"         # 旋转的圆
> param_y = "sin(s + t)"
> 
> # 显式函数同理
> explicit_eq = "sin(x + t)"     # 水平漂移的正弦波
> ```
> 
> `t` 在所有表达式上下文中的语义统一（总是当前合成时间），用户可以自由选择是否让曲线形状随时间变化。

采样点数 `N` 自适应：预览时 ~500，导出时 ~2000。

---

## 7. 视口交互（对标 Desmos / GeoGebra）

### 7.1 设计原则

- **拖拽空白区域 = 平移坐标系**：改变 `x_range` / `y_range`（等价于移动摄像机）
- **拖拽自由点 = 改变点的位置**：在当前位置添加关键帧（auto-keyframe 模式下）
- **曲线不可拖拽**：曲线由方程定义，只能通过属性面板或表达式修改
- **所有视口操作均不改变时间 `t`**：视口导航是空间操作，拖动时间轴指针才是时间操作

### 7.2 操作详解

#### 视口导航（空白区域操作）

| 操作 | 行为 | 实现 |
|------|------|------|
| 鼠标左键拖拽空白区域 | 平移视口 | `pan_x -= dx/zoom`, `pan_y -= dy/zoom`，更新 `x_range` / `y_range` |
| 鼠标滚轮 | 以鼠标位置为中心缩放 | 缩放因子 ~1.15，`x_range`/`y_range` 以鼠标指向的数学坐标为中心收展 |
| `Ctrl` + 滚轮 | 精细缩放 | 缩放因子 ~1.05 |
| 鼠标中键拖拽 | 平移视口（同左键拖拽） | |
| `Home` 键 | 重置视口 | 恢复到合成默认的 `x_range` / `y_range` |
| 双指捏合（触控板） | 缩放 | 同滚轮 |
| 双指拖拽（触控板） | 平移 | 同左键拖拽 |

**缩放算法**（以鼠标位置为中心）：

```python
def zoom_at_point(mouse_sx, mouse_sy, factor, x_range, y_range, comp_w, comp_h):
    """以鼠标屏幕位置为中心缩放"""
    # 鼠标指向的数学坐标
    mx = x_range[0] + mouse_sx / comp_w * (x_range[1] - x_range[0])
    my = y_range[1] - mouse_sy / comp_h * (y_range[1] - y_range[0])
    
    # 缩放
    x_span = (x_range[1] - x_range[0]) * factor
    y_span = (y_range[1] - y_range[0]) * factor
    
    # 以 mx, my 为中心重建范围
    x_range_new = [mx - x_span * (mouse_sx / comp_w),
                   mx + x_span * (1 - mouse_sx / comp_w)]
    y_range_new = [my - y_span * (1 - mouse_sy / comp_h),
                   my + y_span * (mouse_sy / comp_h)]
    return x_range_new, y_range_new
```

#### 图层选择

| 操作 | 行为 |
|------|------|
| 点击自由点 | 选中该点（显示选中框 + 属性面板更新） |
| 点击曲线上的任意位置 | 选中该曲线层（曲线高亮） |
| 点击坐标轴/网格 | 选中对应的自动图层 |
| 框选（拖拽空白区域开始 + `Shift`） | 矩形选择范围内的所有可选图层 |
| `Ctrl + 点击` | 多选（追加选中） |
| `Escape` | 取消所有选中 |
| 点击空白区域 | 取消选中 |

#### 拖拽自由点

自由点是唯一可以在视口中拖拽移动的图层类型。

| 操作 | 行为 |
|------|------|
| 拖拽选中的自由点 | 点跟随鼠标移动（屏幕坐标 → 数学坐标），释放时写入当前位置 |
| 拖拽时的求值模式 | 实时求值 `x_expr` / `y_expr` 并在表达式中临时 override `x` / `y` 为拖拽位置；或切换到关键帧模式 |

**拖拽点的两种工作模式**（可在合成设置中切换）：

| 模式 | 行为 |
|------|------|
| **Auto-Keyframe（默认）** | 拖拽释放时，在当前时间自动添加/更新 `x` 和 `y` 的关键帧。如果没有关键帧轨道则自动创建。 |
| **Static** | 拖拽只修改静态默认值（`x_expr.value`），不创建关键帧。用于设置点的初始位置。 |

> 如果点为表达式驱动（`x_expr.expression` 非空），拖拽时弹出提示："该属性由表达式控制，拖拽将清除表达式并切换到关键帧模式。是否继续？"

#### 右键菜单

| 菜单位置 | 菜单项 |
|---------|--------|
| 空白区域 | 新建点（在此坐标） / 新建2D曲线 / 重置视口 / 合成设置 |
| 自由点上 | 删除点 / 复制点 / 切换尾迹 / 属性 |
| 曲线上 | 删除曲线 / 复制曲线 / 曲线设置 / 属性 |
| 网格/坐标轴上 | 隐藏 / 属性 |

#### 键盘交互

| 快捷键 | 行为 |
|--------|------|
| `Delete` / `Backspace` | 删除选中图层 |
| `Ctrl + D` | 复制选中图层 |
| `Home` | 重置视口 |
| `+` / `-` | 放大 / 缩小视口（以视口中心） |
| `V` | 选择工具（默认） |
| `H` | 手形工具（临时切换到平移模式） |

### 7.3 视口状态指示

```
┌──────────────────────────────────┐
│                          ⬆ y    │  ← 轴标签始终可见
│                          │      │
│     ·点A(2.3, 1.5)      │      │  ← 选中点显示坐标
│          ●               │      │
│         ╱                │      │
│   ════════════════       │      │  ← 选中曲线高亮
│        ╱                 │      │
│       ●                  │      │
│      ╱                   │      │
│  ───○────────────────→ x │      │
│     ╱                    │      │
│    ● 点B(-1.8, -2.1)     │      │
│                           │      │
│ ┌──────────────────────┐  │      │
│ │ 鼠标: (3.42, -1.87)  │  │      │  ← 信息叠加层（左下角）
│ │ 视口: x∈[-10,10]     │  │      │
│ │       y∈[-5.6,5.6]   │  │      │
│ │ 帧: 126  t: 4.200s   │  │      │
│ └──────────────────────┘  │      │
└──────────────────────────────────┘
```

### 7.4 交互优先级

```
视口中的鼠标事件处理优先级（从高到低）：
1. 拖拽已选中的自由点
2. 点击未选中的自由点（选中）
3. 点击曲线（选中）
4. 点击坐标轴/网格（选中）
5. 空白区域拖拽（平移视口）
6. 右键（弹出菜单）
7. 滚轮（缩放）
```

画布上正在拖拽点时，时间轴不会推进（即使正在播放）。这允许用户在播放过程中实时调整点的轨迹。
