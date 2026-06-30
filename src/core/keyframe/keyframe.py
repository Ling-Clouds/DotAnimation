"""关键帧数据结构与通道."""

from dataclasses import dataclass, field
from typing import Any, List

from .easing import Interpolation, interpolate


@dataclass
class Keyframe:
    """单个关键帧."""
    time: float                           # 时间位置（秒）
    value: float                          # 值（标量）
    interpolation: Interpolation = Interpolation.LINEAR
    strength: float = 1.0                 # ease 力度
    cp_in: tuple[float, float] = (0.4, 0.0)    # bezier 入控制点
    cp_out: tuple[float, float] = (0.2, 1.0)   # bezier 出控制点


class KeyframeChannel:
    """单个属性的关键帧通道.

    维护一个按时间排序的关键帧列表，支持求值和编辑.
    """

    def __init__(self, default_value: float = 0.0):
        self.keyframes: List[Keyframe] = []
        self.default_value: float = default_value

    # ── 求值 ──

    def evaluate(self, time: float) -> float:
        """在指定时间求值.

        Args:
            time: 时间（秒）.

        Returns:
            插值后的值.
        """
        if not self.keyframes:
            return self.default_value

        # 边界情况
        if time <= self.keyframes[0].time:
            return self.keyframes[0].value
        if time >= self.keyframes[-1].time:
            return self.keyframes[-1].value

        # 二分查找前后关键帧
        kf_prev, kf_next = self._find_surrounding(time)
        if kf_prev is None or kf_next is None:
            return self.default_value

        # 归一化时间
        span = kf_next.time - kf_prev.time
        t = (time - kf_prev.time) / span if span > 0 else 0.0

        return interpolate(
            t, kf_prev.value, kf_next.value,
            kf_prev.interpolation,
            kf_prev.strength,
            kf_prev.cp_in, kf_prev.cp_out,
        )

    def _find_surrounding(self, time: float) -> tuple[Keyframe | None, Keyframe | None]:
        """找到 time 前后的两个关键帧."""
        lo, hi = 0, len(self.keyframes) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.keyframes[mid].time <= time:
                lo = mid
            else:
                hi = mid - 1
        prev = self.keyframes[lo]
        next_ = self.keyframes[lo + 1] if lo + 1 < len(self.keyframes) else prev
        return prev, next_

    # ── 编辑 ──

    def add(self, time: float, value: float,
            interpolation: Interpolation = Interpolation.LINEAR,
            strength: float = 1.0) -> Keyframe:
        """添加关键帧（如果同时间已存在则更新值）.

        Returns:
            添加或更新的 Keyframe.
        """
        kf = Keyframe(time=time, value=value,
                      interpolation=interpolation, strength=strength)

        for i, existing in enumerate(self.keyframes):
            if existing.time == time:
                self.keyframes[i] = kf
                return kf

        self.keyframes.append(kf)
        self.keyframes.sort(key=lambda k: k.time)
        return kf

    def remove(self, time: float) -> bool:
        """移除指定时间的关键帧.

        Returns:
            True 如果找到并移除.
        """
        for i, kf in enumerate(self.keyframes):
            if kf.time == time:
                self.keyframes.pop(i)
                return True
        return False

    def remove_all(self):
        """清除所有关键帧."""
        self.keyframes.clear()

    def move(self, old_time: float, new_time: float) -> bool:
        """移动关键帧到新时间.

        Returns:
            True 如果成功.
        """
        for kf in self.keyframes:
            if kf.time == old_time:
                kf.time = new_time
                self.keyframes.sort(key=lambda k: k.time)
                return True
        return False

    def has_keyframes(self) -> bool:
        """是否有关键帧."""
        return len(self.keyframes) > 0

    def keyframe_count(self) -> int:
        """关键帧数量."""
        return len(self.keyframes)

    def __repr__(self):
        return f"KeyframeChannel({self.keyframe_count()} kfs, default={self.default_value})"
