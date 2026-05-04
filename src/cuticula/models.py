from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Iterable, Literal

Pattern = Literal["straight", "wavy", "curly", "coily", "mixed", "unknown"]
Texture = Literal["fine", "medium", "coarse", "unknown"]
Density = Literal["low", "medium", "high", "unknown"]
DryingSpeed = Literal["fast", "normal", "slow", "unknown"]
ZoneKind = Literal["scalp_roots", "mids", "ends", "custom"]


def clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


@dataclass(frozen=True)
class ExposureEvent:
    kind: str
    severity: int = 1
    days_ago: int | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ExposureEvent":
        return cls(kind=str(data.get("kind", "friction")), severity=int(data.get("severity", 1)), days_ago=data.get("days_ago"))


@dataclass(frozen=True)
class StrandSignal:
    roughness: int = 0
    tangling: int = 0
    limpness: int = 0
    waxiness: int = 0
    squeakiness: int = 0
    snap_breakage: int = 0
    stretch_gumminess: int = 0
    dryness: int = 0
    frizz_humidity: int = 0
    dullness: int = 0
    oiliness: int = 0
    itchy_flaky_scalp: int = 0
    scalp_pain: bool = False
    bleeding_crusting: bool = False
    sudden_patchy_loss: bool = False
    chemical_burn_or_allergy: bool = False
    severe_mats_near_skin: bool = False
    child_distress: bool = False
    product_beads: bool = False
    product_disappears: bool = False
    conditioner_does_nothing: bool = False
    poor_lather: bool = False
    recent_protein_mask: bool = False
    recent_heavy_oil_silicone: bool = False
    recent_cowash_dry_shampoo: bool = False
    improved_after_clarifying: bool = False
    improved_after_conditioning: bool = False
    dries_fast: bool = False
    dries_slow: bool = False
    wet_sleeping: bool = False
    full_wetting_per_week: int = 2

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "StrandSignal":
        if not data:
            return cls()
        allowed = cls.__dataclass_fields__.keys()
        return cls(**{k: v for k, v in data.items() if k in allowed})


@dataclass(frozen=True)
class DetangleMethod:
    wetness: str = "damp"
    tool: str = "wide-tooth comb"
    sectioning: bool = True
    section_count: int = 4
    slip_used: bool = True
    starts_at: str = "ends"
    time_pressure: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "DetangleMethod":
        if not data:
            return cls()
        allowed = cls.__dataclass_fields__.keys()
        return cls(**{k: v for k, v in data.items() if k in allowed})


@dataclass(frozen=True)
class HairZone:
    label: str
    kind: ZoneKind = "custom"
    pattern: Pattern = "unknown"
    texture: Texture = "unknown"
    density: Density = "unknown"
    chemical_history: tuple[str, ...] = ()
    age_of_fiber_rank: int = 1
    confidence: float = 0.7
    signals: StrandSignal = field(default_factory=StrandSignal)
    exposures: tuple[ExposureEvent, ...] = ()
    detangle: DetangleMethod = field(default_factory=DetangleMethod)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "HairZone":
        exposures = tuple(ExposureEvent.from_dict(e) for e in data.get("exposures", []))
        chem = tuple(data.get("chemical_history", ()))
        return cls(
            label=str(data.get("label", data.get("kind", "zone"))),
            kind=data.get("kind", "custom"),
            pattern=data.get("pattern", "unknown"),
            texture=data.get("texture", "unknown"),
            density=data.get("density", "unknown"),
            chemical_history=chem,
            age_of_fiber_rank=int(data.get("age_of_fiber_rank", 1)),
            confidence=float(data.get("confidence", 0.7)),
            signals=StrandSignal.from_dict(data.get("signals")),
            exposures=exposures,
            detangle=DetangleMethod.from_dict(data.get("detangle")),
        )

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["chemical_history"] = list(self.chemical_history)
        return data


@dataclass(frozen=True)
class WashContext:
    water_hardness: str = "unknown"
    climate_humidity: str = "unknown"
    no_new_products: bool = False
    fragrance_sensitive: bool = False
    swimmer: bool = False
    wash_frequency_per_week: int = 2

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "WashContext":
        if not data:
            return cls()
        allowed = cls.__dataclass_fields__.keys()
        return cls(**{k: v for k, v in data.items() if k in allowed})


@dataclass(frozen=True)
class Assessment:
    zone_label: str
    state_labels: tuple[str, ...]
    scores: dict[str, float]
    porosity: str
    confidence: float
    contributing_signals: tuple[str, ...]
    wash_plan: tuple[str, ...]
    detangle_plan: tuple[str, ...]
    experiment: str
    safety_notes: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def zones_from_payload(payload: dict[str, Any]) -> tuple[HairZone, ...]:
    raw = payload.get("zones", [])
    if not isinstance(raw, Iterable):
        raise ValueError("JSON input must contain a 'zones' list")
    zones = tuple(HairZone.from_dict(z) for z in raw)
    if not zones:
        raise ValueError("JSON input must define at least one hair zone")
    return zones
