"""
research/inspect_shap.py

Quick inspection of the existing SHAP output (data/processed/penalty_shap.parquet)
before writing the real summary script. Run this first, paste me the output,
and I'll write the actual SHAP-importance aggregation against your real columns
instead of guessing at the schema.
"""

import pandas as pd

df = pd.read_parquet("data/processed/penalty_shap.parquet")

print("=== Shape ===")
print(df.shape)
print()

print("=== Columns and dtypes ===")
print(df.dtypes)
print()

print("=== First 5 rows ===")
print(df.head().to_string())
print()

print("=== Any columns with 'shap' in the name ===")
shap_cols = [c for c in df.columns if "shap" in c.lower()]
print(shap_cols if shap_cols else "(none found by name match — check columns above manually)")