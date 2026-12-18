import asyncio

import httpx


class ProviderError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


async def request_json(client: httpx.AsyncClient, url: str, params: dict) -> object:
    for attempt in range(2):
        try:
            response = await client.get(url, params=params, timeout=3.0)
            if response.status_code == 429:
                raise ProviderError(429, "Provider rate limited. Try again later.")
            if response.status_code >= 500:
                failure = ProviderError(503, "Provider unavailable.")
            elif response.status_code != 200:
                raise ProviderError(502, "Provider rejected the request.")
            else:
                return response.json()
        except httpx.TimeoutException:
            failure = ProviderError(504, "Provider request timed out.")
        except httpx.RequestError:
            failure = ProviderError(503, "Cannot reach provider.")
        except ValueError:
            raise ProviderError(502, "Invalid provider response.") from None
        if not attempt:
            await asyncio.sleep(0.2)
    raise failure
