"""One shared Sarvam client, and one simple error type."""
import os
from functools import lru_cache

import httpx
from dotenv import load_dotenv
from sarvamai import SarvamAI
from sarvamai.core.api_error import ApiError

# The SDK waits for Retry-After and retries a 429 once. It never retries a 402.
REQUEST = {"max_retries": 1, "timeout_in_seconds": 20}


class SarvamError(Exception):
    """reason is credits, busy or unavailable. It never contains the student's words."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@lru_cache
def get_client() -> SarvamAI:
    load_dotenv()
    return SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])


def call(function, **kwargs):
    try:
        return function(**kwargs, request_options=REQUEST)
    except ApiError as error:
        raise SarvamError({402: "credits", 429: "busy"}.get(error.status_code, "unavailable")) from None
    except httpx.HTTPError:
        raise SarvamError("unavailable") from None
