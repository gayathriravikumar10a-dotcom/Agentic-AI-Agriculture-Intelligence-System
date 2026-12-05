
import logging
import os
import time
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    OpenAI,
    RateLimitError,
)

# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

MODEL_NAME = os.getenv(
    "OPENROUTER_MODEL",
    "openrouter/free",
).strip()

REQUEST_TIMEOUT = 45.0
MAX_ATTEMPTS = 2
RETRY_DELAY = 2.0

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

logger = logging.getLogger(__name__)


# --------------------------------------------------
# OPENROUTER CLIENT
# --------------------------------------------------

@lru_cache(maxsize=1)
def get_client():
    """Initialize and cache the OpenRouter client."""

    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()

    if not api_key:
        raise ValueError(
            "OPENROUTER_API_KEY is missing. "
            "Please configure it in your .env file."
        )

    if not MODEL_NAME:
        raise ValueError("OPENROUTER_MODEL cannot be empty.")

    active_client = OpenAI(
        api_key=api_key,
        base_url=OPENROUTER_BASE_URL,
        timeout=REQUEST_TIMEOUT,
        max_retries=0,
        default_headers={
            "HTTP-Referer": "https://github.com",
            "X-Title": "Agentic AI Agriculture Intelligence System",
        },
    )

    logger.info(
        "OpenRouter client initialized. "
        "Timeout: %s seconds; SDK retries: 0",
        REQUEST_TIMEOUT,
    )

    return active_client


# --------------------------------------------------
# BACKWARD-COMPATIBLE SHARED CLIENT
# --------------------------------------------------

class LazyClientProxy:
    """Initialize the actual client only when it is accessed."""

    def __getattr__(self, name):
        return getattr(get_client(), name)


client = LazyClientProxy()


# --------------------------------------------------
# LLM RESPONSE GENERATION
# --------------------------------------------------

def generate_llm_response(prompt: str) -> str:
    """Generate an LLM response using OpenRouter."""

    if not isinstance(prompt, str):
        return "Error: Prompt must be a string."

    prompt = prompt.strip()

    if not prompt:
        return "Error: Prompt cannot be empty."

    try:
        active_client = get_client()

    except ValueError as error:
        logger.error("LLM configuration error: %s", error)
        return f"LLM configuration error: {error}"

    except Exception:
        logger.exception("Failed to initialize OpenRouter client.")
        return "Error: Unable to initialize the LLM client."

    operation_start = time.perf_counter()

    for attempt in range(1, MAX_ATTEMPTS + 1):

        attempt_start = time.perf_counter()

        logger.info(
            "Starting OpenRouter request (attempt %s/%s)",
            attempt,
            MAX_ATTEMPTS,
        )

        try:
            response = active_client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
            )

            attempt_elapsed = time.perf_counter() - attempt_start

            logger.info(
                "API attempt %s completed in %.2f seconds",
                attempt,
                attempt_elapsed,
            )

            usage = getattr(response, "usage", None)

            if usage is not None:
                logger.info(
                    "OpenRouter token usage | "
                    "Prompt: %s | Completion: %s | Total: %s",
                    getattr(usage, "prompt_tokens", None),
                    getattr(usage, "completion_tokens", None),
                    getattr(usage, "total_tokens", None),
                )
            else:
                logger.warning(
                    "OpenRouter did not provide token usage information."
                )

            logger.info(
                "OpenRouter response model: %s",
                getattr(response, "model", "unknown"),
            )

            if not response.choices:
                logger.error("OpenRouter returned no response choices.")
                return "Error: The LLM returned an empty response."

            content = response.choices[0].message.content

            if not isinstance(content, str) or not content.strip():
                logger.error("OpenRouter returned empty response content.")
                return "Error: The LLM returned empty response content."

            total_elapsed = time.perf_counter() - operation_start

            logger.info(
                "LLM response generated successfully. "
                "Total duration: %.2f seconds",
                total_elapsed,
            )

            return content.strip()

        except RateLimitError as error:
            elapsed = time.perf_counter() - attempt_start

            logger.warning(
                "OpenRouter rate limit on attempt %s after %.2f seconds: %s",
                attempt,
                elapsed,
                error,
            )

            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY)
                continue

            return (
                "Error: OpenRouter rate limit or quota reached. "
                "Please try again later."
            )

        # IMPORTANT: Timeout must come before APIConnectionError.
        except APITimeoutError as error:
            elapsed = time.perf_counter() - attempt_start

            logger.warning(
                "OpenRouter request timed out on attempt %s "
                "after %.2f seconds: %s",
                attempt,
                elapsed,
                error,
            )

            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY)
                continue

            return "Error: OpenRouter request timed out."

        except APIConnectionError as error:
            elapsed = time.perf_counter() - attempt_start

            logger.warning(
                "OpenRouter connection failed on attempt %s "
                "after %.2f seconds: %s",
                attempt,
                elapsed,
                error,
            )

            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY)
                continue

            return "Error: Unable to connect to OpenRouter."

        except APIStatusError as error:
            elapsed = time.perf_counter() - attempt_start
            status_code = error.status_code

            logger.error(
                "OpenRouter API error. Status: %s; "
                "attempt: %s; elapsed: %.2f seconds",
                status_code,
                attempt,
                elapsed,
            )

            retryable = (
                status_code in (408, 409, 429)
                or status_code >= 500
            )

            if retryable and attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY)
                continue

            return (
                f"Error: OpenRouter API returned status "
                f"{status_code}."
            )

        except Exception:
            elapsed = time.perf_counter() - attempt_start

            logger.exception(
                "Unexpected LLM error on attempt %s "
                "after %.2f seconds.",
                attempt,
                elapsed,
            )

            return "Error: An unexpected LLM generation error occurred."

    return "Error: LLM response generation failed."


# --------------------------------------------------
# LOCAL TEST
# --------------------------------------------------

if __name__ == "__main__":

    from agents.logger_config import configure_logging

    configure_logging()

    test_prompt = (
        "Explain the importance of soil health "
        "in sustainable agriculture in 100 words."
    )

    result = generate_llm_response(test_prompt)

    print("\n========== LLM RESPONSE ==========\n")
    print(result)
