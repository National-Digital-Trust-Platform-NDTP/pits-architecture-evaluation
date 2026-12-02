# PITS Architecture Evaluation

Research code and data for the study **Blockchain Architecture and Platform Selection for PITS**
(NDTP Domain 3: Official Artifact Trust & Verification).

The study compares candidate trust architectures for the Public Information Trust System (PITS)
with a requirements-based method: eligibility screening, then an additive multi-attribute value
model (MAVT) with AHP criterion weights, followed by sensitivity and uncertainty analysis.

This repository is kept separate from the PITS application so that experiments do not change the
proof of concept.

## Status

- No research results exist yet. Every number in `config/` that depends on BRIN input is `null`.
- The scripts in `src/` are tested on synthetic data only (see `tests/`).
- Nothing here is an experimental finding until it is recorded in `data/evidence.csv` with a source.

## Structure

| Path | Purpose |
|---|---|
| `config/` | Criteria, candidates, eligibility criteria, workload scenarios and value-function settings |
| `data/` | Evidence records, eligibility assessments, AHP responses |
| `experiments/` | Experiment protocols (E1–E5) and the EC-04 test list |
| `src/pits_eval/` | AHP, value functions, aggregation, sensitivity analysis |
| `tests/` | Unit tests using synthetic data |
| `results/` | Generated outputs (not committed until final) |
| `docs/` | Milestone 1 audit instructions, known fixes to the research document |

## Quick start

```bash
uv sync            # creates .venv and installs dependencies from pyproject.toml / uv.lock
uv run pytest      # runs the tests
```

## Evidence rules

- Every evidence record has a source, an evidence grade (A–D) and a type: `inspected`, `executed`,
  `documented` or `analytical`.
- Evidence grade and numerical uncertainty are recorded separately.
- Never commit private keys, `.env` files or credentials. Use throwaway testnet keys only.

## Next milestone

Milestone 1: technical baseline and eligibility assessment of the existing PITS implementation.
The instructions are in `docs/milestone-1-audit-instructions.md`.
