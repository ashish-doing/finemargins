# Pressure Gaps and Individual Predictability

Paper (`paper.pdf`), A0 poster (`poster.pdf`) and the code behind every number in them.

## Reproduce
Run from the repository root. Needs about 700 MB of free disk.
```
cd research/paper
pip install -r requirements.txt
python fetch_data.py ../../data/raw     # ~560 MB of StatsBomb files, git-ignored; skips files already there
python build.py ../../data/raw
python analysis.py ../../data/raw
python figures.py
pdflatex paper.tex && pdflatex paper.tex
```
Data commit used: statsbomb/open-data 4b73468. Seed 42. Developed on Python 3 / Linux.
Note: the numbers in `paper.tex` and `poster.py` text are typed in; if `results.json` changes, check them.

## Data credit
Data: StatsBomb Open Data, used under the StatsBomb Public Data User Agreement. The data is not
redistributed here.

## Logo (required by StatsBomb before sharing)
Download the logo from the StatsBomb media pack, save it here as `statsbomb_logo.png`, then rebuild the paper and poster.


## Notes for reproducing

- On Windows, run `$env:PYTHONUTF8="1"` (PowerShell) before the scripts, or reading the JSON fails.
- Paper figures used the exact versions in `requirements-paper-run.txt` (Python 3.12). `requirements.txt` works on Python 3.11 and gives the same results.