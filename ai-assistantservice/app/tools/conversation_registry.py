
import json
from pathlib import Path
from typing import Any
from uuid import uuid4
from datetime import datetime, timezone

from app.config import settings


class ConversationRegistry:

    def __init__(self):
        self.registry_dir = Path(settings.data_dir) / "processed"
        self.registry_file = (
            self.registry_dir / "conversation_registry.json"
        )

        self.registry_dir.mkdir(parents=True, exist_ok=True)

        if not self.registry_file.exists():
            self.registry_file.write_text(
                "{}",
                encoding="utf-8"
            )

    def _get_timestamp(self) -> str:
        """Return the current UTC timestamp."""
        return datetime.now(timezone.utc).isoformat()

    def _load_registry(self) -> dict[str, Any]:
        """Load all saved conversations."""

        with self.registry_file.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _save_registry(
        self,
        registry: dict[str, Any]
    ) -> None:
        """Save conversations safely using a temporary file."""

        temp_file = self.registry_file.with_suffix(".tmp")

        with temp_file.open("w", encoding="utf-8") as file:
            json.dump(
                registry,
                file,
                indent=4,
                ensure_ascii=False
            )

        temp_file.replace(self.registry_file)

    def create(self, dataset_id: str) -> str:
        """Create a new conversation for a dataset."""

        if not dataset_id.strip():
            raise ValueError("Dataset ID cannot be empty.")

        registry = self._load_registry()

        conversation_id = str(uuid4())
        timestamp = self._get_timestamp()

        registry[conversation_id] = {
            "conversation_id": conversation_id,
            "dataset_id": dataset_id,
            "messages": [],
            "created_at": timestamp,
            "updated_at": timestamp
        }

        self._save_registry(registry)

        return conversation_id

    def get(
        self,
        conversation_id: str
    ) -> dict[str, Any] | None:
        """Retrieve a conversation by its ID."""

        registry = self._load_registry()

        return registry.get(conversation_id)

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str
    ) -> None:
        """Add a user or assistant message to a conversation."""

        if role not in {"user", "assistant"}:
            raise ValueError(
                "Role must be 'user' or 'assistant'."
            )

        if not content.strip():
            raise ValueError("Message content cannot be empty.")

        registry = self._load_registry()

        conversation = registry.get(conversation_id)

        if conversation is None:
            raise ValueError(
                f"Conversation not found: {conversation_id}"
            )

        conversation["messages"].append({
            "role": role,
            "content": content,
            "timestamp": self._get_timestamp()
        })

        conversation["updated_at"] = self._get_timestamp()

        self._save_registry(registry)

    def get_history(
        self,
        conversation_id: str
    ) -> list[dict[str, str]]:
        """Return conversation messages for the LLM."""

        conversation = self.get(conversation_id)

        if conversation is None:
            raise ValueError(
                f"Conversation not found: {conversation_id}"
            )

        return [
            {
                "role": message["role"],
                "content": message["content"]
            }
            for message in conversation["messages"]
        ]
