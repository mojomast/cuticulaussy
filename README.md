# Cuticula

Cuticula is a local-first Python terminal/TUI tool for hair cuticle porosity, wash-day conditioning, buildup/protein/mineral flags, and detangling risk planning. It models hair by zones (for example scalp/roots, mids, and ends) instead of treating the whole head as one uniform condition.

The app outputs transparent strand-state cards rather than brand or product recommendations. It is designed for practical household hair care: oily roots with dry ends, bleached or heat-styled lengths, hard-water or swimmer contexts, protein-mask stiffness, buildup, rough tangles, and child/caregiver detangling situations.

## What Cuticula analyzes

- Hair zone profiles: label, zone kind, pattern, texture, density, chemical history, exposures, and confidence.
- Porosity/cuticle behavior inferred from multiple observations, never from a single float-test-style rule.
- State flags for high friction, buildup/deposition, mineral coating, protein stiffness, over-cleansing, hygral fatigue, scalp priority, and detangling force risk.
- Scalp-vs-shaft wash plans such as root cleansing with mid/end shielding.
- Detangling plans with slip, sections, ends-first sequence, hold-above-knot technique, and stop rules.
- One-variable experiment recommendations so clarifying, protein, heat, and water changes are not stacked in one attempt.
- Safety boundaries for symptoms outside cosmetic hair-shaft care.

## Install

From the project directory:

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
```

Runtime requires Python 3.10+ and Rich. The optional development extra installs pytest and Textual for richer terminal testing/development.

## Usage

Show help:

```bash
PYTHONPATH=src .venv/bin/python -m cuticula --help
```

Run the built-in sample profile:

```bash
PYTHONPATH=src .venv/bin/python -m cuticula --demo
```

Output JSON:

```bash
PYTHONPATH=src .venv/bin/python -m cuticula --demo --format json
```

Render a Rich-friendly terminal card view:

```bash
PYTHONPATH=src .venv/bin/python -m cuticula --demo --tui
```

Analyze your own JSON profile:

```bash
PYTHONPATH=src .venv/bin/python -m cuticula --input profile.json --format text
```

Example `profile.json`:

```json
{
  "context": {
    "water_hardness": "hard",
    "no_new_products": true,
    "wash_frequency_per_week": 3
  },
  "zones": [
    {
      "label": "oily roots",
      "kind": "scalp_roots",
      "pattern": "wavy",
      "texture": "medium",
      "signals": {
        "oiliness": 4,
        "itchy_flaky_scalp": 2,
        "limpness": 2
      }
    },
    {
      "label": "bleached ends",
      "kind": "ends",
      "chemical_history": ["bleach", "dye"],
      "age_of_fiber_rank": 4,
      "signals": {
        "roughness": 4,
        "tangling": 4,
        "dryness": 4,
        "dries_fast": true,
        "product_disappears": true,
        "conditioner_does_nothing": true
      },
      "exposures": [
        {"kind": "heat", "severity": 3},
        {"kind": "hard_water", "severity": 2}
      ],
      "detangle": {
        "sectioning": false,
        "slip_used": false,
        "starts_at": "roots"
      }
    }
  ]
}
```

## Tests

Run the full test suite:

```bash
.venv/bin/pytest tests/ -q
```

The suite covers domain models, scoring rules, state labels, safety overrides, renderers, and CLI smoke tests.

## Safety and caveats

Cuticula is non-medical, non-diagnostic, and brand-neutral. It does not diagnose alopecia, dermatitis, infections, lice, hormonal conditions, allergies, burns, or scalp disease. It does not provide product-specific medical claims, affiliate recommendations, chemical-processing instructions, or salon replacement advice.

Stop cosmetic experimentation and seek appropriate professional help for sudden patchy hair loss, scalp pain, bleeding/crusting, chemical burns, allergic reactions, severe mats near skin, child distress, traction pain, or symptoms that are rapidly worsening. Conditioners and films can reduce friction and improve feel, but they do not permanently rebuild structurally damaged hair fibers.
