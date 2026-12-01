
import json
import re
from typing import Any

from app.llm.ollama_client import OllamaClient
from app.prompts.dataset_prompts import DATASET_UNDERSTANDING_PROMPT


class DatasetUnderstander:

    def __init__(self):
        self.ollama = OllamaClient()

    def understand(
        self,
        dataset_profile: dict[str, Any],
        user_description: str = ""
    ) -> dict[str, Any]:

        # 1. Prepare the prompt
        prompt = (
            DATASET_UNDERSTANDING_PROMPT
            .replace(
                "{dataset_profile}",
                json.dumps(dataset_profile, ensure_ascii=False)
            )
            .replace(
                "{user_description}",
                user_description or "No description provided."
            )
        )

        # 2. Ask Ollama to understand the dataset
        response = self.ollama.generate(prompt)

        # 3. Parse the model response
        result = self._parse_response(response)

        # 4. Validate the result
        return self._validate_result(result)

    def _parse_response(self, response: str) -> dict[str, Any]:

        response = response.strip()

        response = re.sub(
            r"^```(?:json)?\s*",
            "",
            response
        )

        response = re.sub(r"\s*```$", "", response)

        try:
            result = json.loads(response)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Ollama returned invalid dataset understanding JSON: {error}"
            ) from error

        if not isinstance(result, dict):
            raise ValueError(
                "Dataset understanding must be a JSON object."
            )

        return result

    def _validate_result(
        self,
        result: dict[str, Any]
    ) -> dict[str, Any]:

        required_fields = [
            "business_domain",
            "dataset_purpose",
            "column_groups",
            "possible_relationships",
            "uncertainties"
        ]

        missing_fields = [
            field for field in required_fields
            if field not in result
        ]

        if missing_fields:
            raise ValueError(
                f"Missing fields in dataset understanding: {missing_fields}"
            )

        list_fields = [
            "column_groups",
            "possible_relationships",
            "uncertainties"
        ]

        for field in list_fields:
            if not isinstance(result[field], list):
                raise ValueError(
                    f"'{field}' must be a list."
                )

        return result
