
import json
import zipfile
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

        try:
            self._validate_file_content(path, extension)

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

    def _validate_file_content(self, path: Path, extension: str) -> None:
        with path.open("rb") as file:
            prefix = file.read(8192)

        if not prefix:
            raise ValueError("Dataset is empty.")

        if extension == ".csv":
            if prefix.startswith((b"PK\x03\x04", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1")):
                raise ValueError("File content does not match the CSV extension.")

            if b"\x00" in prefix:
                raise ValueError("CSV file contains binary data.")

            if prefix.lstrip().startswith((b"{", b"[")):
                try:
                    with path.open("r", encoding="utf-8-sig") as file:
                        json.load(file)
                except (UnicodeDecodeError, json.JSONDecodeError):
                    pass
                else:
                    raise ValueError("JSON content does not match the CSV extension.")

        elif extension == ".xlsx":
            with zipfile.ZipFile(path) as workbook:
                entries = workbook.infolist()
                if (
                    len(entries) > 10_000
                    or sum(entry.file_size for entry in entries) > 256 * 1024 * 1024
                    or "[Content_Types].xml" not in workbook.namelist()
                    or "xl/workbook.xml" not in workbook.namelist()
                    or workbook.testzip() is not None
                ):
                    raise ValueError("XLSX workbook is invalid or too large.")

        elif extension == ".xls":
            if not prefix.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
                raise ValueError("File content does not match the XLS extension.")
