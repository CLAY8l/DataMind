import asyncio
from typing import Any

import httpx

from app.config import Settings


class BIError(Exception):
    pass


class BIUnavailable(BIError):
    pass


class BIRejected(BIError):
    pass


class BIClient:
    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
    ):
        self._settings = settings
        self._client = client or httpx.AsyncClient(
            base_url=settings.bi_service_base_url,
            timeout=settings.bi_timeout_seconds,
        )

    async def register_dataset(
        self,
        dataset_id: str,
        bucket: str,
        object_key: str,
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        payload = {
            "dataset_id": dataset_id,
            "storage": {
                "provider": "minio",
                "bucket": bucket,
                "object_key": object_key,
            },
            "metadata": metadata,
        }
        for attempt in range(self._settings.bi_max_retries):
            last_error: BIUnavailable
            try:
                response = await self._client.post(
                    "/api/v1/datasets/register", json=payload
                )
                if 200 <= response.status_code < 300:
                    return response.json()
                if (
                    response.status_code < 500
                    and response.status_code not in {408, 425, 429}
                ):
                    raise BIRejected(
                        f"BI registration rejected ({response.status_code})"
                    )
            except BIRejected:
                raise
            except httpx.HTTPError as request_error:
                last_error = BIUnavailable(
                    f"BI registration request failed ({type(request_error).__name__})"
                )
            else:
                last_error = BIUnavailable(
                    f"BI registration unavailable ({response.status_code})"
                )

            if attempt + 1 == self._settings.bi_max_retries:
                raise last_error
            await asyncio.sleep(min(2**attempt, 8))
        raise BIUnavailable("BI registration exhausted retries")

    async def close(self) -> None:
        await self._client.aclose()
