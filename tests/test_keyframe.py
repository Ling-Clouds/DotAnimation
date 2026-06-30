"""关键帧系统单元测试."""

import pytest

from src.core.keyframe import Keyframe, KeyframeChannel
from src.core.keyframe.easing import Interpolation, interpolate


# ── 插值函数测试 ──

class TestInterpolation:
    def test_hold(self):
        assert interpolate(0.0, 0, 100, Interpolation.HOLD) == 0
        assert interpolate(0.5, 0, 100, Interpolation.HOLD) == 0
        assert interpolate(1.0, 0, 100, Interpolation.HOLD) == 100

    def test_linear(self):
        assert interpolate(0.0, 0, 100, Interpolation.LINEAR) == 0.0
        assert interpolate(0.5, 0, 100, Interpolation.LINEAR) == 50.0
        assert interpolate(1.0, 0, 100, Interpolation.LINEAR) == 100.0

    def test_ease_in(self):
        v = interpolate(0.5, 0, 100, Interpolation.EASE_IN, strength=1.0)
        # ease_in: t^2 → 0.25 → 25
        assert 20 < v < 30

    def test_ease_out(self):
        v = interpolate(0.5, 0, 100, Interpolation.EASE_OUT, strength=1.0)
        # ease_out: 1-(1-t)^2 → 0.75 → 75
        assert 70 < v < 80

    def test_ease_in_out(self):
        v = interpolate(0.5, 0, 100, Interpolation.EASE_IN_OUT)
        assert v == 50.0  # 中点对称

    def test_bezier(self):
        # 标准 ease: cp_in=(0.42,0), cp_out=(0.58,1)
        v = interpolate(0.5, 0, 100, Interpolation.BEZIER,
                        cp_in=(0.42, 0.0), cp_out=(0.58, 1.0))
        assert 0 < v < 100


# ── KeyframeChannel 测试 ──

class TestKeyframeChannel:
    def test_empty_channel_returns_default(self):
        ch = KeyframeChannel(default_value=42.0)
        assert ch.evaluate(5.0) == 42.0
        assert ch.evaluate(100.0) == 42.0

    def test_single_keyframe(self):
        ch = KeyframeChannel()
        ch.add(3.0, 100.0)
        assert ch.evaluate(0.0) == 100.0   # 之前取第一个
        assert ch.evaluate(3.0) == 100.0
        assert ch.evaluate(10.0) == 100.0  # 之后取最后一个

    def test_two_keyframes_linear(self):
        ch = KeyframeChannel()
        ch.add(0.0, 0.0, Interpolation.LINEAR)
        ch.add(10.0, 100.0, Interpolation.LINEAR)
        assert ch.evaluate(5.0) == 50.0
        assert ch.evaluate(0.0) == 0.0
        assert ch.evaluate(10.0) == 100.0

    def test_three_keyframes(self):
        ch = KeyframeChannel()
        ch.add(0.0, 0.0, Interpolation.LINEAR)
        ch.add(5.0, 100.0, Interpolation.LINEAR)
        ch.add(10.0, 0.0, Interpolation.LINEAR)
        assert ch.evaluate(2.5) == 50.0   # 0→100 中间
        assert ch.evaluate(7.5) == 50.0   # 100→0 中间
        assert ch.evaluate(5.0) == 100.0

    def test_update_same_time(self):
        """同一时间添加 → 更新值."""
        ch = KeyframeChannel()
        ch.add(5.0, 100.0)
        ch.add(5.0, 200.0)
        assert ch.keyframe_count() == 1
        assert ch.evaluate(5.0) == 200.0

    def test_remove_keyframe(self):
        ch = KeyframeChannel()
        ch.add(3.0, 100.0)
        assert ch.keyframe_count() == 1
        assert ch.remove(3.0) == True
        assert ch.keyframe_count() == 0
        assert ch.remove(99.0) == False

    def test_move_keyframe(self):
        ch = KeyframeChannel()
        ch.add(0.0, 0.0)
        ch.add(10.0, 100.0)
        assert ch.move(10.0, 5.0) == True
        assert ch.evaluate(5.0) == 100.0
        assert ch.move(99.0, 50.0) == False

    def test_remove_all(self):
        ch = KeyframeChannel()
        ch.add(1.0, 10.0)
        ch.add(2.0, 20.0)
        ch.remove_all()
        assert ch.keyframe_count() == 0

    def test_out_of_bounds(self):
        ch = KeyframeChannel()
        ch.add(5.0, 50.0, Interpolation.LINEAR)
        ch.add(10.0, 100.0, Interpolation.LINEAR)
        assert ch.evaluate(0.0) == 50.0   # 之前
        assert ch.evaluate(20.0) == 100.0 # 之后

    def test_sorted_after_add(self):
        """添加乱序的关键帧应自动排序."""
        ch = KeyframeChannel()
        ch.add(10.0, 100.0)
        ch.add(0.0, 0.0)
        ch.add(5.0, 50.0)
        times = [kf.time for kf in ch.keyframes]
        assert times == [0.0, 5.0, 10.0]

    def test_ease_evaluation(self):
        ch = KeyframeChannel()
        ch.add(0.0, 0.0, Interpolation.EASE_IN_OUT)
        ch.add(10.0, 100.0, Interpolation.EASE_IN_OUT)
        v = ch.evaluate(5.0)
        assert v == 50.0  # ease_in_out 中点 = 线性中点


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
