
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
    "OLLAMA_MODEL",
    "qwen3:4b",
).strip()

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434/v1",
).strip()

REQUEST_TIMEOUT = float(
    os.getenv("OLLAMA_TIMEOUT", "180")
)

MAX_ATTEMPTS = 2
RETRY_DELAY = 2.0

logger = logging.getLogger(__name__)


# --------------------------------------------------
# OLLAMA CLIENT
# --------------------------------------------------

@lru_cache(maxsize=1)
def get_client():
    """Initialize and cache the local Ollama client."""

    if not MODEL_NAME:
        raise ValueError("OLLAMA_MODEL cannot be empty.")

    if not OLLAMA_BASE_URL:
        raise ValueError("OLLAMA_BASE_URL cannot be empty.")

    active_client = OpenAI(
        api_key="ollama",
        base_url=OLLAMA_BASE_URL,
        timeout=REQUEST_TIMEOUT,
        max_retries=0,
    )

    logger.info(
        "Ollama client initialized. "
        "Model: %s | URL: %s | Timeout: %s seconds",
        MODEL_NAME,
        OLLAMA_BASE_URL,
        REQUEST_TIMEOUT,
    )

    return active_client


# --------------------------------------------------
# BACKWARD-COMPATIBLE SHARED CLIENT
# --------------------------------------------------

class LazyClientProxy:
    """Initialize the actual client only when accessed."""

    def __getattr__(self, name):
        return getattr(get_client(), name)


client = LazyClientProxy()


# --------------------------------------------------
# LLM RESPONSE GENERATION
# --------------------------------------------------

def generate_llm_response(prompt: str) -> str:
    """Generate an LLM response using local Ollama."""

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
        logger.exception("Failed to initialize Ollama client.")
        return "Error: Unable to initialize the Ollama client."

    operation_start = time.perf_counter()

    for attempt in range(1, MAX_ATTEMPTS + 1):

        attempt_start = time.perf_counter()

        logger.info(
            "Starting Ollama request (attempt %s/%s)",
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
                "Ollama request completed in %.2f seconds",
                attempt_elapsed,
            )

            usage = getattr(response, "usage", None)

            if usage is not None:
                logger.info(
                    "Ollama token usage | "
                    "Prompt: %s | Completion: %s | Total: %s",
                    getattr(usage, "prompt_tokens", None),
                    getattr(usage, "completion_tokens", None),
                    getattr(usage, "total_tokens", None),
                )

            logger.info(
                "Ollama response model: %s",
                getattr(response, "model", "unknown"),
            )

            if not response.choices:
                logger.error("Ollama returned no response choices.")
                return "Error: The LLM returned an empty response."

            content = response.choices[0].message.content

            if not isinstance(content, str) or not content.strip():
                logger.error("Ollama returned empty response content.")
                return "Error: The LLM returned empty response content."

            total_elapsed = time.perf_counter() - operation_start

            logger.info(
                "LLM response generated successfully. "
                "Total duration: %.2f seconds",
                total_elapsed,
            )

            return content.strip()

        except RateLimitError as error:
            logger.warning(
                "Ollama request rate limited on attempt %s: %s",
                attempt,
                error,
            )

            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY)
                continue

            return (
                 "Error: Ollama rate limit or quota reached. "
                 "Please try again later."
            )

        # Timeout must come before APIConnectionError.
        except APITimeoutError as error:
            elapsed = time.perf_counter() - attempt_start

            logger.warning(
                "Ollama request timed out on attempt %s "
                "after %.2f seconds: %s",
                attempt,
                elapsed,
                error,
            )

            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY)
                continue

            return (
                "Error: Ollama request timed out. "
                "The local model may need more processing time."
            )

        except APIConnectionError as error:
            logger.warning(
                "Unable to connect to Ollama on attempt %s: %s",
                attempt,
                error,
            )

            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY)
                continue

            return (
                "Error: Unable to connect to Ollama. "
                "Check that Ollama is running on localhost:11434."
            )

        except APIStatusError as error:
            status_code = error.status_code

            logger.error(
                "Ollama API error. Status: %s; attempt: %s",
                status_code,
                attempt,
            )

            retryable = (
                status_code in (408, 409, 429)
                or status_code >= 500
            )

            if retryable and attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY)
                continue

            return (
                f"Error: Ollama API returned status {status_code}."
            )

        except Exception:
            logger.exception(
                "Unexpected Ollama error on attempt %s.",
                attempt,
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

    print("\n========== OLLAMA RESPONSE ==========\n")
    print(result)
