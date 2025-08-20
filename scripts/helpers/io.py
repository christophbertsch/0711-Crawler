import pandas as pd
from pathlib import Path

def load_any_dataframe(path: str):
    """Load dataframe from various formats with fallback handling"""
    p = Path(path)
    s = p.suffix.lower()
    
    try:
        if s in [".xlsx", ".xls"]:
            return pd.read_excel(p)
        elif s in [".txt", ".tsv"]:
            # Try tab, then csv fallback
            try:
                return pd.read_csv(p, sep="\t", engine="python")
            except Exception:
                return pd.read_csv(p, engine="python")
        else:
            # Default to CSV with various encodings
            for encoding in ['utf-8', 'latin-1', 'cp1252']:
                try:
                    return pd.read_csv(p, engine="python", encoding=encoding)
                except UnicodeDecodeError:
                    continue
            # If all encodings fail, try with error handling
            return pd.read_csv(p, engine="python", encoding='utf-8', errors='replace')
    except Exception as e:
        raise Exception(f"Failed to load {path}: {e}")

def save_dataframe(df: pd.DataFrame, path: str):
    """Save dataframe to various formats"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    
    s = p.suffix.lower()
    if s in [".xlsx", ".xls"]:
        df.to_excel(p, index=False)
    else:
        df.to_csv(p, index=False, encoding='utf-8')