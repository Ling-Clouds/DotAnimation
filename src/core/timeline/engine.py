"""时间轴引擎."""

from enum import Enum
from typing import Callable


class LoopMode(Enum):
    NONE = "none"
    LOOP = "loop"
    PING_PONG = "ping_pong"


class TimelineEngine:
    """时间轴引擎 — 管理播放状态和时间推进.

    用法:
        timeline = TimelineEngine(duration=10.0, fps=30)
        timeline.on_time_changed = lambda t: print(f"time={t}")
        timeline.play()
    """

    def __init__(self, duration: float = 10.0, fps: float = 30.0):
        self.duration: float = max(0.0, duration)
        self.fps: float = max(0.1, fps)
        self.current_time: float = 0.0
        self.is_playing: bool = False
        self.loop_mode: LoopMode = LoopMode.NONE
        self.work_area_start: float = 0.0
        self.work_area_end: float = duration

        # 反向播放状态 (ping_pong)
        self._direction: int = 1  # 1 = 正向, -1 = 反向

        # 回调
        self.on_time_changed: Callable[[float], None] | None = None
        self.on_play_state_changed: Callable[[bool], None] | None = None

    # ── 播放控制 ──

    def play(self):
        """开始播放."""
        self.is_playing = True
        self._notify_play_state()

    def pause(self):
        """暂停."""
        self.is_playing = False
        self._notify_play_state()

    def stop(self):
        """停止并回到工作区起点."""
        self.is_playing = False
        self.current_time = self.work_area_start
        self._direction = 1
        self._notify_time()
        self._notify_play_state()

    def seek(self, time: float):
        """跳转到指定时间."""
        self.current_time = max(0.0, min(self.duration, time))
        self._notify_time()

    def step_forward(self, frames: int = 1):
        """前进指定帧数."""
        dt = frames / self.fps
        self._advance_time(dt)

    def step_backward(self, frames: int = 1):
        """后退指定帧数."""
        dt = -frames / self.fps
        self._advance_time(dt)

    def tick(self) -> float:
        """推进一帧（由外部定时器调用）.

        通常在播放时每帧调用一次.

        Returns:
            更新后的 current_time.
        """
        if not self.is_playing:
            return self.current_time
        dt = 1.0 / self.fps
        self._advance_time(dt)
        return self.current_time

    # ── 内部 ──

    def _advance_time(self, dt: float):
        """推进时间，处理循环/边界."""
        new_time = self.current_time + dt * self._direction

        match self.loop_mode:
            case LoopMode.NONE:
                new_time = max(self.work_area_start,
                               min(self.work_area_end, new_time))
                if new_time == self.work_area_end and dt > 0:
                    self.is_playing = False
                    self._notify_play_state()
                if new_time == self.work_area_start and dt < 0:
                    self.is_playing = False
                    self._notify_play_state()

            case LoopMode.LOOP:
                span = self.work_area_end - self.work_area_start
                if span > 0:
                    if new_time > self.work_area_end:
                        new_time = self.work_area_start + (new_time - self.work_area_end) % span
                    elif new_time < self.work_area_start:
                        new_time = self.work_area_end - (self.work_area_start - new_time) % span

            case LoopMode.PING_PONG:
                if new_time > self.work_area_end:
                    new_time = self.work_area_end - (new_time - self.work_area_end)
                    self._direction = -1
                elif new_time < self.work_area_start:
                    new_time = self.work_area_start + (self.work_area_start - new_time)
                    self._direction = 1

        self.current_time = max(0.0, min(self.duration, new_time))
        self._notify_time()

    def _notify_time(self):
        """通知时间变化."""
        if self.on_time_changed:
            self.on_time_changed(self.current_time)

    def _notify_play_state(self):
        """通知播放状态变化."""
        if self.on_play_state_changed:
            self.on_play_state_changed(self.is_playing)

    # ── 属性 ──

    @property
    def current_frame(self) -> int:
        """当前帧序号."""
        return int(self.current_time * self.fps)

    @property
    def frame_count(self) -> int:
        """总帧数."""
        return int(self.duration * self.fps)

    @property
    def frame_duration(self) -> float:
        """每帧时长."""
        return 1.0 / self.fps

    def __repr__(self):
        return (f"TimelineEngine(duration={self.duration}, fps={self.fps}, "
                f"time={self.current_time:.3f}, playing={self.is_playing})")
