"""Legacy import namespace for NAHCTrack (formerly CHART)."""
from .config import TrackerConfig
from .tracker import ByteTrack, CHART, NAHCTrack

__version__ = "0.5.0"
__all__ = ["NAHCTrack", "CHART", "ByteTrack", "TrackerConfig"]
