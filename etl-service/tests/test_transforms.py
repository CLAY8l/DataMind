import pytest
import pandas as pd
import numpy as np
from app.transforms import (
    clean_column_names,
    handle_missing_values,
    remove_duplicates,
    validate_schema,
    transform_dataset
)


def test_clean_column_names():
    df = pd.DataFrame({
        " Customer ID ": [1, 2],
        "Email-Address": ["a@b.com", "c@d.com"],
        "Order Total ($)": [100.5, 200.0]
    })
    cleaned_df = clean_column_names(df)
    # Hyphens are standardized to underscores (email_address) which is standard for e-commerce datasets
    assert list(cleaned_df.columns) == ["customer_id", "email_address", "order_total"]


def test_remove_duplicates():
    df = pd.DataFrame({
        "id": [1, 2, 2],
        "val": ["a", "b", "b"]
    })
    result_df = remove_duplicates(df)
    assert len(result_df) == 2


def test_handle_missing_values():
    df = pd.DataFrame({
        "age": [20, np.nan, 30],
        "city": ["Paris", None, "London"]
    })
    filled_df = handle_missing_values(df, strategy="fill")
    assert filled_df.isnull().sum().sum() == 0
    assert filled_df["city"].iloc[1] == "Unknown"


def test_validate_schema():
    df = pd.DataFrame({
        "customer_id": [1, 2],
        "email": ["x@y.com", "z@w.com"]
    })
    is_valid, missing = validate_schema(df, ["customer_id", "email", "signup_date"])
    assert is_valid is False
    assert "signup_date" in missing


def test_transform_dataset():
    df = pd.DataFrame({
        " Customer ID ": [1, 2, 2],
        "Email": ["a@b.com", "c@d.com", "c@d.com"],
        "Total Amount": [100.0, None, None]
    })
    result = transform_dataset(df, required_columns=["customer_id", "email", "total_amount"])
    assert len(result) == 2  # duplicate removed & missing handled
    assert "customer_id" in result.columns
    assert result.isnull().sum().sum() == 0
