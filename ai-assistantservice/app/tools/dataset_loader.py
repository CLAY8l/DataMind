
from pathlib import Path

import pandas as pd

from app.config import settings


class DatasetLoader:

    SUPPORTED_FORMATS = {
        ".csv",
        ".xlsx",
        ".xls",
        ".json"
    }

    def __init__(self):
        self.data_dir = Path(settings.data_dir)

    def load(self, file_path: str) -> pd.DataFrame:
        """
        Load a dataset and return a Pandas DataFrame.
        """

        path = Path(file_path)

        # 1. Check whether the file exists
        if not path.exists():
            raise FileNotFoundError(
                f"Dataset not found: {file_path}"
            )

        # 2. Check the file format
        extension = path.suffix.lower()

        if extension not in self.SUPPORTED_FORMATS:
            raise ValueError(
                f"Unsupported file format: {extension}"
            )

        # 3. Check file size
        max_size = settings.max_upload_size_mb * 1024 * 1024

        if path.stat().st_size > max_size:
            raise ValueError(
                f"Dataset exceeds the maximum size of "
                f"{settings.max_upload_size_mb} MB"
            )

        # 4. Load the dataset
        try:

            if extension == ".csv":
                df = pd.read_csv(path)

            elif extension in [".xlsx", ".xls"]:
                df = pd.read_excel(path)

            elif extension == ".json":
                df = pd.read_json(path)

            # 5. Validate the result
            if df.empty:
                raise ValueError("Dataset is empty.")

            if len(df.columns) == 0:
                raise ValueError("Dataset has no columns.")

            return df

        except (ValueError, FileNotFoundError):
            raise

        except Exception as error:
            raise ValueError(
                f"Could not load dataset: {error}"
            ) from error
