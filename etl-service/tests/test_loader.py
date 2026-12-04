import os
import pytest
import pandas as pd
from app.loader import ETLLoader
from app.config import settings


def test_etl_loader_local(tmp_path):
    # Override local output dir to use pytest tmp_path
    settings.etl_load_mode = "local"
    settings.etl_local_output_dir = str(tmp_path)

    df = pd.DataFrame({
        "customer_id": [1, 2],
        "email": ["a@b.com", "c@d.com"]
    })

    loader = ETLLoader()
    results = loader.save(df, "test_output.csv")

    assert "local_path" in results
    assert os.path.exists(results["local_path"])

    saved_df = pd.read_csv(results["local_path"])
    assert len(saved_df) == 2
    assert "customer_id" in saved_df.columns
