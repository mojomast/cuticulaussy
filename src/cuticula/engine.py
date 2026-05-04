from __future__ import annotations

from .models import Assessment, HairZone, WashContext, clamp

SAFETY_BOUNDARY = (
    "Cuticula is non-medical fiber-care guidance. It does not diagnose hair loss, "
    "dermatitis, infection, lice, burns, or allergies; stop experiments and seek an appropriate clinician, "
    "dermatologist, salon professional, or caregiver support when safety flags appear."
)


def _exp(zone: HairZone, *kinds: str) -> int:
    names = set(kinds)
    return sum(max(0, min(5, e.severity)) for e in zone.exposures if e.kind in names)


def _has_chem(zone: HairZone, *names: str) -> bool:
    wanted = set(names)
    return bool(wanted.intersection(set(zone.chemical_history)))


def score_zone(zone: HairZone, context: WashContext | None = None) -> dict[str, float]:
    context = context or WashContext()
    s = zone.signals
    chem_damage = 12 if _has_chem(zone, "bleach", "relaxer", "dye") else 0
    heat_weather = _exp(zone, "heat", "sun", "chlorine", "friction") * 3
    friction = clamp(s.roughness * 8 + s.tangling * 8 + s.squeakiness * 6 + s.dryness * 5 + s.snap_breakage * 5 + chem_damage + heat_weather - (12 if s.improved_after_conditioning else 0))
    buildup = clamp(s.limpness * 10 + s.waxiness * 14 + s.dullness * 5 + (18 if s.product_beads else 0) + (15 if s.recent_heavy_oil_silicone else 0) + (12 if s.recent_cowash_dry_shampoo else 0) + (14 if s.improved_after_clarifying else 0) - s.squeakiness * 4)
    mineral = clamp((24 if context.water_hardness == "hard" else 0) + (16 if context.swimmer else 0) + _exp(zone, "hard_water", "chlorine") * 8 + s.dullness * 6 + s.roughness * 4 + (14 if s.conditioner_does_nothing else 0) + (10 if s.poor_lather else 0))
    protein = clamp((30 if s.recent_protein_mask else 0) + s.snap_breakage * 9 + s.roughness * 4 + s.tangling * 4 + s.dryness * 5 - (15 if s.improved_after_conditioning else 0))
    overcleansed = clamp(s.squeakiness * 12 + s.dryness * 8 + s.roughness * 5 + (10 if zone.kind == "ends" else 0) - s.limpness * 4 - s.waxiness * 4)
    scalp_priority = clamp(s.oiliness * 8 + s.itchy_flaky_scalp * 13 + (40 if s.scalp_pain else 0) + (40 if s.bleeding_crusting else 0))
    high_porosity_indicators = sum([s.dries_fast, s.product_disappears, s.stretch_gumminess > 1, zone.age_of_fiber_rank >= 3, _has_chem(zone, "bleach", "dye")])
    low_porosity_indicators = sum([s.dries_slow, s.product_beads, s.limpness > 2])
    porosity_score = clamp(50 + high_porosity_indicators * 12 - low_porosity_indicators * 12)
    hygral = clamp((porosity_score - 45) * 0.8 + max(0, s.full_wetting_per_week - 3) * 8 + (15 if s.wet_sleeping else 0) + (10 if s.dries_slow else 0))
    detangle = clamp(friction * 0.55 + s.tangling * 8 + (12 if not zone.detangle.slip_used else 0) + (12 if not zone.detangle.sectioning else 0) + (15 if zone.detangle.starts_at == "roots" else 0) + (8 if zone.detangle.time_pressure else 0))
    safety = clamp((100 if (s.chemical_burn_or_allergy or s.sudden_patchy_loss) else 0) + (80 if s.bleeding_crusting or s.scalp_pain else 0) + (75 if s.severe_mats_near_skin else 0) + (60 if s.child_distress else 0))
    return {
        "friction": round(friction, 1),
        "buildup": round(buildup, 1),
        "mineral": round(mineral, 1),
        "protein_stiffness": round(protein, 1),
        "overcleansed": round(overcleansed, 1),
        "scalp_priority": round(scalp_priority, 1),
        "porosity_score": round(porosity_score, 1),
        "hygral_fatigue": round(hygral, 1),
        "detangle_force_risk": round(detangle, 1),
        "safety_override": round(safety, 1),
    }


def infer_porosity(scores: dict[str, float]) -> str:
    p = scores["porosity_score"]
    if p >= 65:
        return "higher porosity / weathered behavior (inferred from multiple observations)"
    if p <= 35:
        return "lower porosity / resistant-to-wetting behavior (inferred, not a float-test diagnosis)"
    return "mixed or medium porosity behavior; keep logging zone-specific responses"


def labels_from_scores(scores: dict[str, float]) -> tuple[str, ...]:
    if scores["safety_override"] >= 60:
        return ("escalate / stop experimenting",)
    labels = []
    thresholds = {
        "scalp_priority": "scalp-needs-priority",
        "friction": "high-friction / under-conditioned",
        "buildup": "buildup or over-deposited film",
        "mineral": "mineral-coated / hard-water context",
        "protein_stiffness": "protein-stiffened",
        "overcleansed": "over-cleansed / squeaky-dry",
        "hygral_fatigue": "hygral-fatigue-prone",
        "detangle_force_risk": "detangling-force risk",
    }
    for key, label in thresholds.items():
        if scores[key] >= 55:
            labels.append(label)
    return tuple(labels or ["unclear / log one careful wash attempt"])


def contributing_signals(zone: HairZone, scores: dict[str, float]) -> tuple[str, ...]:
    s = zone.signals
    out = []
    if s.roughness or s.tangling:
        out.append("roughness/tangling raise cuticle-friction concern")
    if s.limpness or s.waxiness or s.product_beads:
        out.append("limp, waxy, or beading behavior raises buildup concern")
    if s.recent_protein_mask:
        out.append("recent protein mask plus stiffness/breakage can indicate protein-film overload")
    if scores["mineral"] >= 45:
        out.append("hard-water/swim/dull-rough pattern raises mineral deposit concern")
    if s.oiliness or s.itchy_flaky_scalp:
        out.append("scalp oil/itch/flakes may constrain the wash plan")
    if not out:
        out.append("signals are mild or mixed; confidence is intentionally conservative")
    return tuple(out)


def make_wash_plan(zone: HairZone, context: WashContext, scores: dict[str, float]) -> tuple[str, ...]:
    if scores["safety_override"] >= 60:
        return ("Pause cosmetic experiments until the safety issue is addressed.", "Avoid traction, harsh brushing, heat, and chemical services on the affected area.")
    plan = []
    if scores["scalp_priority"] >= 45 or zone.kind == "scalp_roots":
        plan.append("Cleanse scalp/roots deliberately; let runoff reach lengths rather than scrubbing fragile shaft areas.")
    if zone.kind in {"mids", "ends"} or scores["friction"] >= 45:
        plan.append("Pre-shield mids/ends with conditioner or water-compatible slip before cleansing; condition mids/ends after rinse.")
    if scores["buildup"] >= 55:
        plan.append("Consider one gentle clarifying wash for coated lengths only if buildup evidence is strong; do not pair with protein or heat changes.")
    if scores["mineral"] >= 55:
        plan.append("Use a hard-water/mineral-removal category step or softer-water rinse strategy; avoid assuming more conditioner will solve deposits.")
    if scores["protein_stiffness"] >= 55:
        plan.append("Skip protein masks temporarily; use flexible slip/conditioning and reassess after one wash cycle.")
    if scores["overcleansed"] >= 55:
        plan.append("Reduce cleansing strength on lengths; avoid squeaky-clean endpoints and add friction control while drying.")
    if context.no_new_products:
        plan.append("No-new-products mode: change process first—zone cleansing, pre-condition ends, gentler towel handling, and slower detangling.")
    plan.append("Dry with low-friction handling; avoid tight wet styles and high heat when roughness or bleach/heat history is present.")
    return tuple(dict.fromkeys(plan))


def make_detangle_plan(zone: HairZone, scores: dict[str, float]) -> tuple[str, ...]:
    risk = scores["detangle_force_risk"]
    sections = max(4, min(10, zone.detangle.section_count if zone.detangle.sectioning else 6)) if risk >= 45 else max(2, zone.detangle.section_count)
    return (
        f"Use {sections} sections with generous slip before tension rises.",
        "Start at ends, then move upward; never rake from roots through knots.",
        "Hold hair above the knot to keep force off the scalp and follicle area.",
        "Prefer fingers or a wide-tooth tool first; escalate tool stiffness only after slip improves.",
        "Stop for pain, child distress, scalp pulling, mats near skin, snapping sounds, or rising frustration.",
    )


def recommend_experiment(zone: HairZone, scores: dict[str, float]) -> str:
    if scores["safety_override"] >= 60:
        return "No cosmetic experiment: document timing/symptoms/exposures and seek appropriate professional help."
    ordered = sorted(((v, k) for k, v in scores.items() if k not in {"porosity_score", "safety_override"}), reverse=True)
    top = ordered[0][1]
    mapping = {
        "buildup": "Run one buildup test wash: change only cleansing strength, then log wet feel, dry feel, and day-two limpness.",
        "mineral": "Change only the water/mineral variable once, then log lather, roughness, shine, and conditioner response.",
        "protein_stiffness": "Remove protein for one wash cycle only; add slip/conditioning and compare brittleness and tangles.",
        "friction": "Change only slip/conditioning placement on mids/ends; compare detangling force and dried roughness.",
        "overcleansed": "Change only shampoo placement/strength; avoid cleansing lengths directly and compare squeakiness/dryness.",
        "scalp_priority": "Change only scalp cleansing timing/placement; keep shaft conditioning stable.",
        "hygral_fatigue": "Change only wetting/drying process; reduce unnecessary full wetting and avoid sleeping wet.",
        "detangle_force_risk": "Change only detangling sequence: slip, sections, ends-first, and hold-above-knot.",
    }
    return mapping.get(top, "Log one wash without stacking product, heat, protein, or clarifying changes.")


def safety_notes(zone: HairZone, scores: dict[str, float]) -> tuple[str, ...]:
    s = zone.signals
    notes = [SAFETY_BOUNDARY]
    if s.chemical_burn_or_allergy:
        notes.append("Chemical burn or allergic-reaction concern: rinse if currently exposed and seek urgent professional guidance.")
    if s.sudden_patchy_loss:
        notes.append("Sudden patchy hair loss is outside cosmetic shaft-care scope; seek clinical evaluation.")
    if s.scalp_pain or s.bleeding_crusting:
        notes.append("Pain, bleeding, or crusting scalp should be evaluated rather than covered by stronger products.")
    if s.severe_mats_near_skin or s.child_distress:
        notes.append("Severe mats near skin or child distress require stop rules and possibly professional detangling support.")
    notes.append("Avoid brand-specific claims and DIY chemical processing; conditioners can reduce friction but do not permanently rebuild structural damage.")
    return tuple(notes)


def analyze_zone(zone: HairZone, context: WashContext | None = None) -> Assessment:
    context = context or WashContext()
    scores = score_zone(zone, context)
    labels = labels_from_scores(scores)
    confidence = clamp(zone.confidence * 70 + len(contributing_signals(zone, scores)) * 6 - (20 if labels == ("unclear / log one careful wash attempt",) else 0), 5, 95) / 100
    return Assessment(
        zone_label=zone.label,
        state_labels=labels,
        scores=scores,
        porosity=infer_porosity(scores),
        confidence=round(confidence, 2),
        contributing_signals=contributing_signals(zone, scores),
        wash_plan=make_wash_plan(zone, context, scores),
        detangle_plan=make_detangle_plan(zone, scores),
        experiment=recommend_experiment(zone, scores),
        safety_notes=safety_notes(zone, scores),
    )


def analyze_profile(zones: tuple[HairZone, ...] | list[HairZone], context: WashContext | None = None) -> tuple[Assessment, ...]:
    return tuple(analyze_zone(z, context) for z in zones)


def sample_profile() -> tuple[tuple[HairZone, ...], WashContext]:
    from .models import ExposureEvent, StrandSignal, DetangleMethod

    zones = (
        HairZone(
            label="oily itchy roots",
            kind="scalp_roots",
            pattern="wavy",
            texture="medium",
            density="high",
            signals=StrandSignal(oiliness=4, itchy_flaky_scalp=2, limpness=2),
            exposures=(ExposureEvent("hard_water", 2),),
        ),
        HairZone(
            label="bleached rough ends",
            kind="ends",
            pattern="wavy",
            texture="medium",
            density="high",
            chemical_history=("bleach", "dye"),
            age_of_fiber_rank=4,
            signals=StrandSignal(roughness=4, tangling=4, dryness=4, snap_breakage=2, dries_fast=True, product_disappears=True, conditioner_does_nothing=True, full_wetting_per_week=4),
            exposures=(ExposureEvent("heat", 3), ExposureEvent("sun", 2), ExposureEvent("hard_water", 2)),
            detangle=DetangleMethod(sectioning=False, slip_used=False, starts_at="roots", time_pressure=True),
        ),
    )
    return zones, WashContext(water_hardness="hard", no_new_products=False, wash_frequency_per_week=3)
