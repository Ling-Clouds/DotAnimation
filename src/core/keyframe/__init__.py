"""关键帧系统."""

from .keyframe import Keyframe, KeyframeChannel
from .easing import Interpolation, interpolate

__all__ = ["Keyframe", "KeyframeChannel", "Interpolation", "interpolate"]
