"""Cuticula: local-first hair fiber wash-day and damage-control planning."""

from .models import HairZone, StrandSignal, ExposureEvent, WashContext, Assessment
from .engine import analyze_profile, sample_profile

__all__ = [
    "HairZone",
    "StrandSignal",
    "ExposureEvent",
    "WashContext",
    "Assessment",
    "analyze_profile",
    "sample_profile",
]

__version__ = "0.1.0"
