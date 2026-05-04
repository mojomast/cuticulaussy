import json
import subprocess
import sys

import pytest

from cuticula.app import CuticulaApp, load_assessments, main
from cuticula.engine import analyze_profile, analyze_zone, labels_from_scores, sample_profile, score_zone
from cuticula.models import DetangleMethod, ExposureEvent, HairZone, StrandSignal, WashContext, zones_from_payload
from cuticula.renderer import render_json, render_text


def zone(**kwargs):
    data = dict(label="z", kind="ends", signals=StrandSignal())
    data.update(kwargs)
    return HairZone(**data)


def test_app_instantiates():
    assert CuticulaApp() is not None


def test_strand_signal_from_dict_ignores_unknown():
    sig = StrandSignal.from_dict({"roughness": 3, "unknown": 99})
    assert sig.roughness == 3


def test_hair_zone_from_dict_parses_nested():
    z = HairZone.from_dict({"label": "ends", "signals": {"tangling": 4}, "exposures": [{"kind": "heat", "severity": 2}]})
    assert z.signals.tangling == 4
    assert z.exposures[0].kind == "heat"


def test_zones_from_payload_requires_zones():
    with pytest.raises(ValueError):
        zones_from_payload({"zones": []})


def test_friction_score_high_for_rough_tangles_bleach_heat():
    z = zone(chemical_history=("bleach",), signals=StrandSignal(roughness=4, tangling=4, dryness=3), exposures=(ExposureEvent("heat", 3),))
    assert score_zone(z)["friction"] >= 70


def test_buildup_score_high_for_waxy_limp_beading_oils():
    z = zone(signals=StrandSignal(limpness=4, waxiness=4, product_beads=True, recent_heavy_oil_silicone=True))
    assert score_zone(z)["buildup"] >= 80


def test_mineral_score_high_with_hard_water_and_poor_lather():
    z = zone(signals=StrandSignal(dullness=3, roughness=2, conditioner_does_nothing=True, poor_lather=True), exposures=(ExposureEvent("hard_water", 2),))
    assert score_zone(z, WashContext(water_hardness="hard"))["mineral"] >= 70


def test_protein_stiffness_score_high_after_protein_mask():
    z = zone(signals=StrandSignal(recent_protein_mask=True, snap_breakage=3, roughness=3, tangling=3))
    assert score_zone(z)["protein_stiffness"] >= 65


def test_overcleansed_score_high_for_squeaky_dry_ends():
    z = zone(kind="ends", signals=StrandSignal(squeakiness=4, dryness=4, roughness=2))
    assert score_zone(z)["overcleansed"] >= 75


def test_scalp_priority_for_oily_itchy_roots():
    z = zone(kind="scalp_roots", signals=StrandSignal(oiliness=4, itchy_flaky_scalp=3))
    assert score_zone(z)["scalp_priority"] >= 70


def test_high_porosity_requires_multiple_observations():
    z = zone(age_of_fiber_rank=4, chemical_history=("bleach",), signals=StrandSignal(dries_fast=True, product_disappears=True))
    assert "higher porosity" in analyze_zone(z).porosity


def test_low_porosity_inferred_from_multiple_resistant_signals():
    z = zone(signals=StrandSignal(dries_slow=True, product_beads=True, limpness=3))
    assert "lower porosity" in analyze_zone(z).porosity


def test_single_fast_drying_does_not_force_high_porosity():
    z = zone(signals=StrandSignal(dries_fast=True))
    assert analyze_zone(z).porosity.startswith("mixed")


def test_hygral_fatigue_for_frequent_wetting_wet_sleeping():
    z = zone(age_of_fiber_rank=4, chemical_history=("bleach",), signals=StrandSignal(dries_fast=True, product_disappears=True, full_wetting_per_week=6, wet_sleeping=True))
    assert score_zone(z)["hygral_fatigue"] >= 55


def test_detangle_risk_for_roots_first_no_slip_no_sections():
    z = zone(signals=StrandSignal(tangling=4, roughness=3), detangle=DetangleMethod(sectioning=False, slip_used=False, starts_at="roots", time_pressure=True))
    assert score_zone(z)["detangle_force_risk"] >= 75


def test_safety_override_for_burn():
    z = zone(signals=StrandSignal(chemical_burn_or_allergy=True))
    a = analyze_zone(z)
    assert a.state_labels == ("escalate / stop experimenting",)
    assert "No cosmetic experiment" in a.experiment


def test_safety_notes_for_patchy_loss():
    z = zone(signals=StrandSignal(sudden_patchy_loss=True))
    assert any("Sudden patchy" in n for n in analyze_zone(z).safety_notes)


def test_no_new_products_plan_mentions_process_changes():
    z = zone(signals=StrandSignal(roughness=3, tangling=3))
    a = analyze_zone(z, WashContext(no_new_products=True))
    assert any("No-new-products" in p for p in a.wash_plan)


def test_labels_unclear_for_mild_signals():
    assert labels_from_scores(score_zone(zone())) == ("unclear / log one careful wash attempt",)


def test_analyze_profile_returns_assessments_for_all_zones():
    zones, context = sample_profile()
    assessments = analyze_profile(zones, context)
    assert len(assessments) == 2
    assert assessments[0].zone_label == "oily itchy roots"


def test_renderer_text_contains_sections():
    text = render_text(analyze_profile(*sample_profile()))
    assert "Cuticula strand-state report" in text
    assert "Detangling risk plan" in text
    assert "Safety boundaries" in text


def test_renderer_json_valid():
    data = json.loads(render_json(analyze_profile(*sample_profile())))
    assert isinstance(data, list)
    assert "scores" in data[0]


def test_load_assessments_demo_default():
    assert len(load_assessments(demo=True)) == 2


def test_main_demo_text_outputs_report(capsys):
    assert main(["--demo", "--format", "text"]) == 0
    assert "strand-state report" in capsys.readouterr().out


def test_main_demo_json_outputs_json(capsys):
    assert main(["--demo", "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["zone_label"]


def test_cli_module_help_smoke():
    result = subprocess.run([sys.executable, "-m", "cuticula", "--help"], text=True, capture_output=True)
    assert result.returncode == 0
    assert "Cuticula" in result.stdout or "cuticula" in result.stdout


def test_cli_analyze_json_file(tmp_path):
    p = tmp_path / "profile.json"
    p.write_text(json.dumps({"context": {"water_hardness": "hard"}, "zones": [{"label": "ends", "kind": "ends", "signals": {"roughness": 4, "tangling": 3}}]}))
    result = subprocess.run([sys.executable, "-m", "cuticula", "--input", str(p), "--format", "text"], text=True, capture_output=True)
    assert result.returncode == 0
    assert "Zone: ends" in result.stdout


def test_wash_plan_separates_scalp_and_shaft():
    z = zone(kind="scalp_roots", signals=StrandSignal(oiliness=4, itchy_flaky_scalp=2, roughness=3, tangling=3))
    plan = " ".join(analyze_zone(z).wash_plan)
    assert "scalp/roots" in plan and "mids/ends" in plan


def test_experiment_is_one_variable():
    z = zone(signals=StrandSignal(limpness=4, waxiness=4, product_beads=True))
    assert "one" in analyze_zone(z).experiment.lower() or "only" in analyze_zone(z).experiment.lower()
