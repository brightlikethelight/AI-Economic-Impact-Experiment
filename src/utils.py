
from __future__ import annotations
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Union, List, Optional

# Global seed value (cached after first read)
_SEED: Optional[int] = None

def get_seed() -> int:
    """Read the random seed from .seeds/random_state file.

    Returns:
        int: The random seed value (default 42 if file not found)
    """
    global _SEED
    if _SEED is not None:
        return _SEED

    seed_file = Path(__file__).parent.parent / ".seeds" / "random_state"
    try:
        with open(seed_file, 'r') as f:
            content = f.read().strip()
            _SEED = int(content)
    except (FileNotFoundError, ValueError):
        # Fallback to default seed if file not found or invalid
        _SEED = 42

    return _SEED

def rng() -> np.random.Generator:
    """Return a numpy random generator with fixed seed for reproducibility.

    Returns:
        np.random.Generator: Seeded random number generator
    """
    seed = get_seed()
    return np.random.default_rng(seed)

def assert_no_missing(df: pd.DataFrame, cols: Optional[Union[str, List[str]]] = None,
                      msg: Optional[str] = None) -> None:
    """Assert that specified columns have no missing values.

    Args:
        df: DataFrame to check
        cols: Column name(s) to check. If None, checks all columns.
        msg: Custom error message

    Raises:
        AssertionError: If any missing values are found
    """
    if cols is None:
        cols = df.columns.tolist()
    elif isinstance(cols, str):
        cols = [cols]

    missing_info = []
    for col in cols:
        if col not in df.columns:
            raise ValueError(f"Column '{col}' not found in DataFrame")

        n_missing = df[col].isna().sum()
        if n_missing > 0:
            missing_info.append(f"{col}: {n_missing} missing")

    if missing_info:
        if msg is None:
            msg = f"Missing values found in columns: {', '.join(missing_info)}"
        raise AssertionError(msg)
