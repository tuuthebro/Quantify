"""
Thin helpers for reading/writing cached DataFrames.
"""
from pathlib import Path
import pandas as pd
from app.core.config import settings

DATA_DIR = Path(settings.data_dir)


def save_df(df: pd.DataFrame, name: str, subdir: str = "") -> Path:
    folder = DATA_DIR / subdir if subdir else DATA_DIR
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.parquet"
    df.to_parquet(path)
    return path


def load_df(name: str, subdir: str = "") -> pd.DataFrame:
    folder = DATA_DIR / subdir if subdir else DATA_DIR
    path = folder / f"{name}.parquet"
    if not path.exists():
        raise FileNotFoundError(f"Cached file not found: {path}")
    return pd.read_parquet(path)


def list_cached(subdir: str = "prices") -> list[str]:
    folder = DATA_DIR / subdir
    if not folder.exists():
        return []
    return [p.stem for p in sorted(folder.glob("*.parquet"))]
