# Research — EPFL Paper Materials

Everything in this folder was added AFTER the IBM SkillsBuild AI Builders
Challenge judging concluded (June 2026). None of it is part of the judged
hackathon submission — see the root [`README.md`](../README.md) scope note
and the [`v1.0.0`](../../releases/tag/v1.0.0) release tag for what was judged.

This folder supports a first-author academic paper submitted to the EPFL
European AI Summer Research Program (student society round), based on the
findings from the FineMargins project.

## Contents

- `citations.md` — literature review sources for the paper's Related Work section
- `stats_tests.py` — DeLong test (Model B vs xG baseline) + power/MDE analysis (Model A)
- `tournament_breakdown.py` — per-tournament conversion breakdown + homogeneity check
- `xg_matched_analysis.py` — xG-matched shot-quality-bin comparison (in progress)

## Status

Working through the paper in stages; each script's output feeds directly into
the paper's Results section. Numbers here should always match what's actually
reported in the submitted PDF — if you're reading this after submission and
something looks inconsistent, the PDF is authoritative.