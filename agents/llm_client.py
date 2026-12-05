import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import (
    OpenAI,
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    RateLimitError,
)


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

MODEL_NAME = os.getenv(
    "OPENROUTER_MODEL",
    "openrouter/free",
).strip()

logger = logging.getLogger(__name__)


# --------------------------------------------------
# Lazy OpenRouter Client
# --------------------------------------------------

client = None


def get_client():
    """
    Initialize the OpenRouter client only when an API
    request is required.

    This allows imports and offline tests to work
    without an API key.
    """
    global client

    if client is not None:
        return client

    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()

    if not api_key:
        raise ValueError(
            "OPENROUTER_API_KEY is missing. "
            "Add it to the project root .env file."
        )

    model_name = os.getenv(
        "OPENROUTER_MODEL",
        "openrouter/free",
    ).strip()

    if not model_name:
        raise ValueError(
            "OPENROUTER_MODEL is empty. "
            "Configure a valid model in the project root .env file."
        )

    client = OpenAI(
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1",
        timeout=45.0,
        max_retries=0,
        default_headers={
            "HTTP-Referer": (
                "https://github.com/gayathriravikumar10a-dotcom/"
                "Agentic-AI-Agriculture-Intelligence-System"
            ),
            "X-Title": "Agentic AI Agriculture Intelligence System",
        },
    )

    return client


# --------------------------------------------------
# Shared LLM Response Generator
# --------------------------------------------------

def generate_llm_response(prompt: str) -> str:
    """
    Generate an AI response through OpenRouter.

    Handles temporary network and server failures,
    rate limits, invalid responses, and unexpected errors.
    """

    if not isinstance(prompt, str) or not prompt.strip():
        return "Analysis failed: Prompt cannot be empty."

    max_attempts = 2

    for attempt in range(max_attempts):

        try:
            active_client = get_client()

            model_name = os.getenv(
                "OPENROUTER_MODEL",
                "openrouter/free",
            ).strip()

            if not model_name:
                return (
                    "Analysis failed: OPENROUTER_MODEL is empty. "
                    "Configure a valid model."
                )

            response = active_client.chat.completions.create(
                model=model_name,
                messages=[
                    {
                        "role": "user",
                        "content": prompt.strip(),
                    }
                ],
                temperature=0.3,
            )

            if not response.choices:
                logger.warning(
                    "OpenRouter returned no response choices."
                )
                return "Analysis failed: The model returned no choices."

            content = response.choices[0].message.content

            if not isinstance(content, str) or not content.strip():
                logger.warning(
                    "OpenRouter returned an empty response."
                )
                return "Analysis failed: The model returned an empty response."

            logger.info(
                "OpenRouter request completed successfully using model %s.",
                model_name,
            )

            return content.strip()

        except RateLimitError:
            logger.warning(
                "OpenRouter rate limit or quota reached."
            )

            return (
                "Analysis failed: OpenRouter rate limit or quota reached. "
                "Please check your account and model availability."
            )

        except APIConnectionError:
            logger.warning(
                "OpenRouter connection failed (attempt %s/%s).",
                attempt + 1,
                max_attempts,
            )

            if attempt < max_attempts - 1:
                time.sleep(2)
                continue

            return "Analysis failed: Could not connect to OpenRouter."

        except APITimeoutError:
            logger.warning(
                "OpenRouter request timed out (attempt %s/%s).",
                attempt + 1,
                max_attempts,
            )

            if attempt < max_attempts - 1:
                time.sleep(2)
                continue

            return "Analysis failed: OpenRouter request timed out."

        except APIStatusError as error:
            status_code = error.status_code

            logger.warning(
                "OpenRouter API returned HTTP status %s.",
                status_code,
            )

            retryable_statuses = {
                408, 409, 500, 502, 503, 504
            }

            if (
                status_code in retryable_statuses
                and attempt < max_attempts - 1
            ):
                time.sleep(2)
                continue

            return (
                "Analysis failed: OpenRouter API request failed. "
                f"HTTP status: {status_code}."
            )

        except ValueError as error:
            logger.warning("LLM configuration error: %s", error)
            return f"Analysis failed: {error}"

        except Exception as error:
            logger.error(
                "Unexpected OpenRouter error: %s",
                type(error).__name__,
            )

            return (
                "Analysis failed: An unexpected error occurred "
                "while communicating with OpenRouter."
            )

    return "Analysis failed: OpenRouter request could not be completed."
