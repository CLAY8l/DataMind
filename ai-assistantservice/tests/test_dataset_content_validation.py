from unittest.mock import patch

import pandas as pd
import pytest

from app.tools.dataset_loader import DatasetLoader


@pytest.mark.parametrize(
    ("filename", "content"),
    [
        ("rows.csv", b"value\n1\n"),
        ("rows.json", b'[{"value": 1}]'),
    ],
)
def test_loader_accepts_supported_text_formats(tmp_path, filename, content):
    path = tmp_path / filename
    path.write_bytes(content)

    result = DatasetLoader().load(str(path))

    assert result.to_dict(orient="records") == [{"value": 1}]


def test_loader_accepts_xlsx_workbook(tmp_path):
    path = tmp_path / "rows.xlsx"
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        pd.DataFrame({"value": [1]}).to_excel(writer, index=False)

    result = DatasetLoader().load(str(path))

    assert result.to_dict(orient="records") == [{"value": 1}]


def test_loader_accepts_xls_signature_and_uses_excel_parser(tmp_path):
    path = tmp_path / "rows.xls"
    path.write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"x" * 32)
    expected = pd.DataFrame({"value": [1]})

    with patch("app.tools.dataset_loader.pd.read_excel", return_value=expected) as read:
        result = DatasetLoader().load(str(path))

    read.assert_called_once_with(path)
    assert result.to_dict(orient="records") == [{"value": 1}]


def test_loader_rejects_json_disguised_as_csv(tmp_path):
    path = tmp_path / "rows.csv"
    path.write_text('[{"value": 1}]', encoding="utf-8")

    with pytest.raises(ValueError):
        DatasetLoader().load(str(path))
