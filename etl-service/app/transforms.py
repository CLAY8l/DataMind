import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple


def clean_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """
    Standardize DataFrame column names: lowercase, replace spaces/hyphens with underscores,
    and strip leading/trailing whitespace.
    """
    df = df.copy()
    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(r"[\s-]+", "_", regex=True)
        .str.replace(r"[^\w_]", "", regex=True)
        .str.replace(r"_+", "_", regex=True)
        .str.strip("_")
    )
    return df


def handle_missing_values(df: pd.DataFrame, strategy: str = "drop", fill_values: Dict[str, Any] = None) -> pd.DataFrame:
    """
    Handle missing values in the dataframe based on the selected strategy:
    - 'drop': drop rows with any missing values.
    - 'fill': fill missing values using default heuristics or provided fill_values dict.
    """
    df = df.copy()
    if strategy == "drop":
        df = df.dropna()
    elif strategy == "fill":
        if fill_values:
            df = df.fillna(value=fill_values)
        else:
            # Default smart filling
            for col in df.columns:
                if pd.api.types.is_numeric_dtype(df[col]):
                    df[col] = df[col].fillna(df[col].median() if not df[col].empty else 0)
                else:
                    df[col] = df[col].fillna("Unknown")
    return df


def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """
    Remove duplicate rows from the DataFrame.
    """
    df = df.copy()
    return df.drop_duplicates()


def validate_schema(df: pd.DataFrame, required_columns: list) -> Tuple[bool, list]:
    """
    Validate that all required columns are present in the DataFrame.
    Returns (is_valid, missing_columns).
    """
    df_cols = set(df.columns)
    missing = [col for col in required_columns if col not in df_cols]
    return len(missing) == 0, missing


def transform_dataset(df: pd.DataFrame, required_columns: list = None) -> pd.DataFrame:
    """
    Execute full pure transformation pipeline:
    1. Clean column names
    2. Remove duplicates
    3. Handle missing values
    4. Optional schema validation check
    """
    df = clean_column_names(df)
    df = remove_duplicates(df)
    df = handle_missing_values(df, strategy="fill")
    
    if required_columns:
        is_valid, missing = validate_schema(df, [c.lower().strip() for c in required_columns])
        if not is_valid:
            raise ValueError(f"Dataset failed schema validation. Missing required columns: {missing}")
            
    return df
