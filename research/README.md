# Research: pressure gaps and individual predictability

Paper, poster and code for **"Pressure Gaps and Individual Predictability: Evidence from World Cup Penalty and Shot Data"** (revised preprint, December 2026).

An earlier version was submitted to Europe AI Summer Research 2026 and reviewed by three reviewers. This revision corrects several claims in it; the list is in Appendix D of the paper.

## Start here
| File | What it is |
|---|---|
| [`paper/paper.pdf`](paper/paper.pdf) | The paper |
| [`paper/poster.pdf`](paper/poster.pdf) | One-page A0 poster |
| [`paper/`](paper) | Code that rebuilds every number and figure |
| [`archive_v1/`](archive_v1) | Scripts from the version submitted for review. **Superseded**: some of their numbers were withdrawn. Kept for transparency |

## Headline results (all with 95% intervals in the paper)
- Shootout penalties converted 9.6 points less often than in-game ones (80/123 vs 59/79; CI −21.7 to +3.5). Not statistically conclusive.
- A pressure-only model reached AUC 0.517 (chance). A shootout yes/no flag can reach 0.554 at most, so this null was expected.
- On late open-play shots, pressure context added no detectable value to xG, and no conversion effect was found at matched shot quality (odds ratio 0.85, CI 0.53 to 1.36).
- Neither a conversion nor a selection mechanism is established.

## Reproduce
```
cd research/paper
pip install -r requirements.txt
python fetch_data.py ../../data/raw   # 192 files, ~560 MB, pinned commit
python build.py ../../data/raw
python analysis.py ../../data/raw
python figures.py
```
Data: StatsBomb Open Data (commit 4b73468), not redistributed here. Seed 42.

## Data credit
Data: StatsBomb Open Data, used under the StatsBomb Public Data User Agreement.


## Notes for reproducing

- On Windows, run `$env:PYTHONUTF8="1"` (PowerShell) before the scripts, or reading the JSON fails.
- Paper figures used the exact versions in `requirements-paper-run.txt` (Python 3.12). `requirements.txt` works on Python 3.11 and gives the same results.