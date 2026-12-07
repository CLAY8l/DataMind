import json
import threading
from pathlib import Path
from typing import Any


class DatasetRegistry:
    """Persist dataset-to-object metadata as JSON for a single service instance."""

    def __init__(self, registry_path: Path):
        self.registry_path = registry_path
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        if not self.registry_path.exists():
            self.registry_path.write_text("{}", encoding="utf-8")

    def get(self, dataset_id: str) -> dict[str, Any] | None:
        with self._lock:
            registry = self._load()
            return registry.get(dataset_id)

    def put(self, dataset_id: str, record: dict[str, Any]) -> None:
        with self._lock:
            registry = self._load()
            registry[dataset_id] = record
            temporary_path = self.registry_path.with_suffix(".tmp")
            temporary_path.write_text(
                json.dumps(registry, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            temporary_path.replace(self.registry_path)

    def _load(self) -> dict[str, Any]:
        with self.registry_path.open("r", encoding="utf-8") as file:
            return json.load(file)
