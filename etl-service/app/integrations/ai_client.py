import httpx

from app.config import Settings


class AIServiceError(Exception):
    pass


class AIAuthenticationError(AIServiceError):
    pass


class AIAccessDenied(AIServiceError):
    pass


class AIServiceUnavailable(AIServiceError):
    pass


class AIClient:
    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
    ):
        self._client = client or httpx.AsyncClient(
            base_url=settings.ai_service_base_url,
            timeout=settings.ai_service_timeout_seconds,
            follow_redirects=False,
        )

    async def authorize_dataset(
        self,
        dataset_id: str,
        authorization: str,
    ) -> None:
        try:
            response = await self._client.get(
                f"/api/v1/datasets/{dataset_id}/access",
                headers={"Authorization": authorization},
            )
        except httpx.RequestError as error:
            raise AIServiceUnavailable from error

        if response.status_code == 204:
            return
        if response.status_code == 401:
            raise AIAuthenticationError
        if response.status_code == 403:
            raise AIAccessDenied
        raise AIServiceUnavailable

    async def close(self) -> None:
        await self._client.aclose()
