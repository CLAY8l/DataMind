
import json
import re
from typing import Any

from app.llm.ollama_client import OllamaClient
from app.prompts.kpi_prompts import KPI_RECOMMENDATION_PROMPT
from app.tools.kpi_catalog import KPI_CATALOG


class KPIAnalyzer:

    def __init__(self):
        self.ollama = OllamaClient()

    def analyze(
        self,
        dataset_understanding: dict[str, Any],
        selected_columns: list[dict[str, Any]],
        user_objective: str = "Identify the most useful business KPIs."
    ) -> dict[str, Any]:

        # 1. Get the names of selected columns
        available_columns = {
            column["name"]
            for column in selected_columns
        }

        # 2. Find KPIs supported by the dataset
        eligible_kpis = self._identify_kpis(available_columns)

        # 3. Ask Ollama to recommend relevant KPIs
        prompt = (
            KPI_RECOMMENDATION_PROMPT
            .replace(
                "{dataset_understanding}",
                json.dumps(dataset_understanding, ensure_ascii=False)
            )
            .replace(
                "{selected_columns}",
                json.dumps(selected_columns, ensure_ascii=False)
            )
            .replace(
                "{kpi_catalog}",
                json.dumps(eligible_kpis, ensure_ascii=False)
            )
            .replace(
                "{user_objective}",
                user_objective
            )
        )

        response = self.ollama.generate(prompt)

        # 4. Parse and validate Ollama's response
        result = self._parse_response(response)

        recommended_kpis = self._validate_recommendations(
            result,
            eligible_kpis
        )

        return {
            "identified_kpis": eligible_kpis,
            "recommended_kpis": recommended_kpis
        }

    def _identify_kpis(
        self,
        available_columns: set[str]
    ) -> list[dict[str, Any]]:

        eligible_kpis = []

        for kpi in KPI_CATALOG:
            required_columns = set(kpi["required_columns"])

            if required_columns.issubset(available_columns):
                eligible_kpis.append(kpi)

        return eligible_kpis

    def _parse_response(self, response: str) -> dict:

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
                f"Ollama returned invalid KPI JSON: {error}"
            ) from error

        if not isinstance(result, dict):
            raise ValueError("KPI response must be a JSON object.")

        if not isinstance(result.get("recommended_kpis"), list):
            raise ValueError(
                "KPI response must contain a recommended_kpis list."
            )

        return result

    def _validate_recommendations(
        self,
        result: dict[str, Any],
        eligible_kpis: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:

        eligible_ids = {
            kpi["id"]
            for kpi in eligible_kpis
        }

        validated = []
        seen = set()

        for recommendation in result["recommended_kpis"]:

            if not isinstance(recommendation, dict):
                continue

            kpi_id = recommendation.get("id")

            if not isinstance(kpi_id, str):
                continue

            if kpi_id not in eligible_ids or kpi_id in seen:
                continue

            seen.add(kpi_id)

            catalog_kpi = next(
                kpi for kpi in eligible_kpis
                if kpi["id"] == kpi_id
            )

            validated.append({
                **catalog_kpi,
                "priority": recommendation.get("priority", "medium"),
                "reason": recommendation.get(
                    "reason",
                    "Relevant to the dataset."
                )
            })

        return validated
