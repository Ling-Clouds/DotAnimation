"""时间轴引擎单元测试."""

import pytest

from src.core.timeline.engine import TimelineEngine, LoopMode


class TestTimelineBasics:
    def test_initial_state(self):
        tl = TimelineEngine(duration=10.0, fps=30)
        assert tl.current_time == 0.0
        assert tl.is_playing == False
        assert tl.duration == 10.0
        assert tl.fps == 30

    def test_frame_properties(self):
        tl = TimelineEngine(duration=10.0, fps=30)
        assert tl.frame_count == 300
        assert tl.frame_duration == pytest.approx(1.0 / 30)
        assert tl.current_frame == 0

    def test_seek(self):
        tl = TimelineEngine(duration=10.0)
        tl.seek(5.0)
        assert tl.current_time == 5.0

    def test_seek_clamp(self):
        tl = TimelineEngine(duration=10.0)
        tl.seek(-5.0)
        assert tl.current_time == 0.0
        tl.seek(20.0)
        assert tl.current_time == 10.0

    def test_step_forward(self):
        tl = TimelineEngine(duration=10.0, fps=30)
        tl.step_forward()
        assert tl.current_time == pytest.approx(1.0 / 30)
        tl.step_forward(10)
        assert tl.current_time == pytest.approx(11.0 / 30)

    def test_step_backward(self):
        tl = TimelineEngine(duration=10.0, fps=30)
        tl.seek(5.0)
        tl.step_backward()
        assert tl.current_time == pytest.approx(5.0 - 1.0 / 30)


class TestPlayback:
    def test_play_pause_stop(self):
        tl = TimelineEngine(duration=10.0, fps=30)
        tl.play()
        assert tl.is_playing == True
        tl.pause()
        assert tl.is_playing == False
        tl.play()
        tl.stop()
        assert tl.is_playing == False
        assert tl.current_time == 0.0

    def test_tick_advances_time(self):
        tl = TimelineEngine(duration=10.0, fps=30)
        tl.play()
        t0 = tl.current_time
        tl.tick()
        assert tl.current_time > t0

    def test_tick_when_paused(self):
        tl = TimelineEngine(duration=10.0, fps=30)
        tl.seek(3.0)
        tl.tick()  # not playing → no change
        assert tl.current_time == 3.0

    def test_stop_resets_to_work_area_start(self):
        tl = TimelineEngine(duration=10.0)
        tl.work_area_start = 2.0
        tl.seek(8.0)
        tl.stop()
        assert tl.current_time == 2.0


class TestLoopModes:
    def test_none_stops_at_end(self):
        tl = TimelineEngine(duration=1.0, fps=30)
        tl.loop_mode = LoopMode.NONE
        tl.play()
        for _ in range(40):  # 超过总帧数
            tl.tick()
            if not tl.is_playing:
                break
        assert tl.is_playing == False
        assert tl.current_time <= tl.duration

    def test_loop_wraps_around(self):
        tl = TimelineEngine(duration=1.0, fps=10)
        tl.work_area_start = 0.0
        tl.work_area_end = 1.0
        tl.loop_mode = LoopMode.LOOP
        tl.seek(0.9)
        tl.play()
        # 应该从 0.9 开始，经过 0.2 秒 → 越过 1.0 → wrap 到 0.1
        tl.tick()  # 0.9 + 0.1 = 1.0 → wrap: 0.0 (+0.0 overflow)
        # 实际上 0.9 + 0.1 = 1.0, 然后 wrap: 0.0
        assert tl.is_playing == True

    def test_ping_pong_reverses(self):
        tl = TimelineEngine(duration=1.0, fps=10)
        tl.loop_mode = LoopMode.PING_PONG
        tl.seek(0.95)
        tl.play()
        tl.tick()  # 0.95 + 0.1 = 1.05 → bounce back to 0.95
        assert tl.current_time < 1.0
        # 方向应反转
        assert tl._direction == -1

    def test_ping_pong_full_cycle(self):
        tl = TimelineEngine(duration=2.0, fps=10)
        tl.loop_mode = LoopMode.PING_PONG
        tl.work_area_start = 0.0
        tl.work_area_end = 2.0
        tl.seek(0.0)
        tl.play()
        # 正向走到尽头
        for _ in range(25):  # 2.5 秒 → 越过边界
            tl.tick()
        # 应该已经在反向
        assert tl._direction == -1


class TestWorkArea:
    def test_play_within_work_area(self):
        tl = TimelineEngine(duration=10.0, fps=30)
        tl.work_area_start = 2.0
        tl.work_area_end = 8.0
        tl.loop_mode = LoopMode.NONE
        # 从 7.96 开始，一次 tick (1/30 ≈ 0.033) 就能超过 8.0
        tl.seek(7.97)
        tl.play()
        tl.tick()
        # 应该停在 work_area_end
        assert tl.is_playing == False
        assert tl.current_time == 8.0


class TestCallbacks:
    def test_time_changed_callback(self):
        calls = []
        tl = TimelineEngine(duration=10.0, fps=30)
        tl.on_time_changed = lambda t: calls.append(t)
        tl.seek(5.0)
        assert len(calls) == 1
        assert calls[0] == 5.0

    def test_play_state_callback(self):
        calls = []
        tl = TimelineEngine()
        tl.on_play_state_changed = lambda playing: calls.append(playing)
        tl.play()
        tl.pause()
        assert calls == [True, False]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
