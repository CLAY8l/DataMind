
import json
from pathlib import Path
from typing import Any

from app.config import settings


class DatasetRegistry:

    def __init__(self):
        self.registry_dir = Path(settings.data_dir) / "processed"
        self.registry_file = self.registry_dir / "dataset_registry.json"

        self.registry_dir.mkdir(parents=True, exist_ok=True)

        if not self.registry_file.exists():
            self.registry_file.write_text(
                "{}",
                encoding="utf-8"
            )

    def _load_registry(self) -> dict[str, Any]:
        with self.registry_file.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _save_registry(self, registry: dict[str, Any]) -> None:
        with self.registry_file.open("w", encoding="utf-8") as file:
            json.dump(registry, file, indent=4, ensure_ascii=False)

    def register(
        self,
        dataset_id: str,
        file_path: str,
        dataset_description: str,
        analysis_result: dict[str, Any]
    ) -> None:

        registry = self._load_registry()

        registry[dataset_id] = {
            "dataset_id": dataset_id,
            "file_path": file_path,
            "dataset_description": dataset_description,
            "analysis_result": analysis_result
        }

        self._save_registry(registry)

    def get(self, dataset_id: str) -> dict[str, Any] | None:

        registry = self._load_registry()

        return registry.get(dataset_id)
