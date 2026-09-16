"""
Gemini AI Client — SDK wrapper with retry and timeout logic.

Gemini is used ONLY as a reasoning/explanation layer.
ALL structural calculations are performed locally.
"""

import asyncio
import json
import logging
import time
from typing import Any

from google import genai
from google.genai import types as genai_types

from app.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Retry / timeout configuration
# ---------------------------------------------------------------------------
MAX_RETRIES: int = 3
BACKOFF_SECONDS: list[float] = [1.0, 2.0, 4.0]
REQUEST_TIMEOUT_SECONDS: float = 30.0


class GeminiClient:
    """Thin wrapper around the ``google-genai`` SDK.

    * Initialises only when a valid API key is present.
    * Adds automatic retry with exponential back-off (1 s → 2 s → 4 s).
    * Adds per-request timeout.
    * Logs every call for debugging.
    """

    def __init__(self) -> None:
        self._client: genai.Client | None = None
        if settings.is_gemini_available:
            try:
                self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
                logger.info("Gemini client initialised (model=%s)", settings.GEMINI_MODEL)
            except Exception as exc:
                logger.warning("Gemini init failed: %s — reasoning layer disabled.", exc)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @property
    def is_available(self) -> bool:
        """``True`` when the SDK client was initialised successfully."""
        return self._client is not None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    async def generate(
        self,
        prompt: str,
        response_schema: Any | None = None,
    ) -> dict[str, Any] | None:
        """Send a prompt to Gemini and return the response.

        Parameters
        ----------
        prompt:
            The full text prompt (system + user parts already merged).
        response_schema:
            Optional Pydantic model or dict describing the desired JSON
            response structure.  When supplied the SDK is told to return
            ``application/json`` and the response is parsed automatically.

        Returns
        -------
        dict | None
            Parsed response dict, or ``None`` on failure / unavailability.
        """
        if not self.is_available:
            logger.debug("Gemini client unavailable — skipping generation.")
            return None

        # Build generation config
        config: dict[str, Any] = {}
        if response_schema is not None:
            config["response_mime_type"] = "application/json"
            config["response_schema"] = response_schema

        last_exception: Exception | None = None

        for attempt in range(1, MAX_RETRIES + 1):
            backoff = BACKOFF_SECONDS[attempt - 1] if attempt <= len(BACKOFF_SECONDS) else BACKOFF_SECONDS[-1]
            request_start = time.monotonic()
            try:
                logger.debug(
                    "Gemini request attempt %d/%d  (model=%s, prompt_len=%d)",
                    attempt,
                    MAX_RETRIES,
                    settings.GEMINI_MODEL,
                    len(prompt),
                )

                # Wrap the synchronous SDK call in a thread so we can
                # enforce an async timeout without blocking the event loop.
                response = await asyncio.wait_for(
                    asyncio.to_thread(
                        self._client.models.generate_content,  # type: ignore[union-attr]
                        model=settings.GEMINI_MODEL,
                        contents=prompt,
                        config=config if config else None,
                    ),
                    timeout=REQUEST_TIMEOUT_SECONDS,
                )

                elapsed = time.monotonic() - request_start
                logger.info(
                    "Gemini response received in %.2f s (attempt %d)",
                    elapsed,
                    attempt,
                )

                # Parse depending on whether a schema was requested
                if response_schema is not None:
                    # The SDK populates `response.parsed` when a schema is
                    # given.  Fall back to raw JSON parsing if that fails.
                    if hasattr(response, "parsed") and response.parsed is not None:
                        return self._to_dict(response.parsed)
                    # Fallback: parse the text manually
                    return json.loads(response.text)
                return {"text": response.text}

            except asyncio.TimeoutError:
                elapsed = time.monotonic() - request_start
                logger.warning(
                    "Gemini request timed out after %.2f s (attempt %d/%d)",
                    elapsed,
                    attempt,
                    MAX_RETRIES,
                )
                last_exception = TimeoutError(
                    f"Gemini request timed out after {REQUEST_TIMEOUT_SECONDS}s"
                )

            except Exception as exc:
                elapsed = time.monotonic() - request_start
                logger.warning(
                    "Gemini request failed after %.2f s (attempt %d/%d): %s",
                    elapsed,
                    attempt,
                    MAX_RETRIES,
                    exc,
                )
                last_exception = exc

            # Back off before next attempt (skip sleep after last attempt)
            if attempt < MAX_RETRIES:
                logger.debug("Backing off %.1f s before retry …", backoff)
                await asyncio.sleep(backoff)

        # All retries exhausted
        logger.error(
            "Gemini generation failed after %d attempts. Last error: %s",
            MAX_RETRIES,
            last_exception,
        )
        return None

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _to_dict(obj: Any) -> dict[str, Any]:
        """Convert a parsed SDK object to a plain dict."""
        if isinstance(obj, dict):
            return obj
        if hasattr(obj, "model_dump"):
            return obj.model_dump()
        if hasattr(obj, "__dict__"):
            return obj.__dict__
        # Last resort: round-trip through JSON
        return json.loads(json.dumps(obj, default=str))


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------
gemini_client = GeminiClient()
