
import json
import re
from typing import Any

from app.llm.ollama_client import OllamaClient
from app.prompts.column_prompts import COLUMN_SELECTION_PROMPT


class ColumnSelector:

    def __init__(self):
        self.ollama = OllamaClient()

    def select_columns(
        self,
        dataset_profile: dict[str, Any],
        dataset_understanding: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Select relevant columns using Ollama.
        """

        prompt = (
            COLUMN_SELECTION_PROMPT
                .replace(
                    "{dataset_profile}",
                    json.dumps(dataset_profile, ensure_ascii=False)
                )
                .replace(
                    "{dataset_understanding}",
                    json.dumps(dataset_understanding, ensure_ascii=False)
                )
        )
        
        # Ask Ollama to interpret the columns
        response = self.ollama.generate(prompt)

        # Convert model response into Python dictionary
        result = self._parse_response(response)  



        result = self._parse_response(response)

        # Validate the model's column names
        result = self._validate_columns(
            result,
            dataset_profile
        )

        return result

    def _parse_response(self, response: str) -> dict:
        """
        Extract JSON from Ollama's response.
        """

        # Remove optional Markdown code fences
        response = response.strip()

        response = re.sub(
            r"^```(?:json)?\s*",
            "",
            response
        )

        response = re.sub(
            r"\s*```$",
            "",
            response
        )

        try:
            return json.loads(response)

        except json.JSONDecodeError as error:
            raise ValueError(
                f"Ollama returned invalid JSON: {error}"
            ) from error

    def _validate_columns(
        self,
        result: dict,
        dataset_profile: dict
    ) -> dict:
        """
        Ensure Ollama only returns existing dataset columns.
        """

        available_columns = set(
            dataset_profile["column_details"].keys()
        )

        selected = []
        excluded = []
        seen = set()

        for column in result.get("columns", []):

            name = column.get("name")

            # Reject unknown or duplicated column names
            if name not in available_columns:
                continue

            if name in seen:
                continue

            seen.add(name)

            if column.get("relevant") is True:
                selected.append(column)

            else:
                excluded.append(column)

        # Columns omitted by the model are not silently lost
        for name in available_columns - seen:
            excluded.append({
                "name": name,
                "role": "unknown",
                "relevant": False,
                "useful_for_kpi": False,
                "potentially_sensitive": False,
                "confidence": 0.0,
                "reason": "Not classified by the model"
            })

        return {
            "selected_columns": selected,
            "excluded_columns": excluded
        }
