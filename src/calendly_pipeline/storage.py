from __future__ import annotations

from pathlib import Path

import pandas as pd


def _clear_data_files(path: Path) -> None:
    if path.exists():
        for pattern in ("*.parquet", "*.csv"):
            for file in path.glob(pattern):
                file.unlink()


def write_table(frame: pd.DataFrame, uri: str, mode: str = "overwrite") -> None:
    """Write a dataframe as Delta when available, otherwise local review files."""
    path = Path(uri)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        from deltalake.writer import write_deltalake

        write_deltalake(str(path), frame, mode=mode)
    except Exception:
        path.mkdir(parents=True, exist_ok=True)
        if mode == "overwrite":
            _clear_data_files(path)
        try:
            frame.to_parquet(path / "part-00000.parquet", index=False)
        except Exception:
            frame.to_csv(path / "part-00000.csv", index=False)


def read_table(uri: str) -> pd.DataFrame:
    path = Path(uri)
    try:
        from deltalake import DeltaTable

        return DeltaTable(str(path)).to_pandas()
    except Exception:
        parquet_files = list(path.glob("*.parquet"))
        if parquet_files:
            return pd.read_parquet(path)
        csv_files = list(path.glob("*.csv"))
        if csv_files:
            return pd.concat((pd.read_csv(file) for file in csv_files), ignore_index=True)
        raise
