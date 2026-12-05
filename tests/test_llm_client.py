from types import SimpleNamespace
from unittest.mock import Mock, patch

import httpx
from openai import RateLimitError, APITimeoutError

from agents.llm_client import generate_llm_response


def create_mock_client():
    """Create a mock OpenRouter client."""
    mock_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=Mock()
            )
        )
    )
    return mock_client


def test_valid_prompt_returns_response():
    mock_client = create_mock_client()

    mock_client.chat.completions.create.return_value = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="Crop rotation improves soil health."
                )
            )
        ]
    )

    with patch(
        "agents.llm_client.get_client",
        return_value=mock_client,
    ):
        result = generate_llm_response("Explain crop rotation.")

    assert result == "Crop rotation improves soil health."
    mock_client.chat.completions.create.assert_called_once()


def test_empty_prompt_is_rejected():
    mock_client = create_mock_client()

    with patch(
        "agents.llm_client.get_client",
        return_value=mock_client,
    ):
        result = generate_llm_response("   ")

    assert "Prompt cannot be empty" in result
    mock_client.chat.completions.create.assert_not_called()


def test_empty_response_is_handled():
    mock_client = create_mock_client()

    mock_client.chat.completions.create.return_value = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=" ")
            )
        ]
    )

    with patch(
        "agents.llm_client.get_client",
        return_value=mock_client,
    ):
        result = generate_llm_response("Explain soil health.")

    assert "empty response" in result.lower()


def test_rate_limit_error_is_handled():
    mock_client = create_mock_client()

    request = httpx.Request(
        "POST",
        "https://openrouter.ai/api/v1/chat/completions",
    )

    response = httpx.Response(
        429,
        request=request,
    )

    mock_client.chat.completions.create.side_effect = RateLimitError(
        "Rate limit reached",
        response=response,
        body=None,
    )

    with patch(
        "agents.llm_client.get_client",
        return_value=mock_client,
    ):
        result = generate_llm_response("Explain irrigation.")

    assert "rate limit or quota reached" in result.lower()


def test_timeout_retries_once():
    mock_client = create_mock_client()

    mock_response = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="Use efficient irrigation."
                )
            )
        ]
    )

    request = httpx.Request(
        "POST",
        "https://openrouter.ai/api/v1/chat/completions",
    )

    mock_client.chat.completions.create.side_effect = [
        APITimeoutError(request=request),
        mock_response,
    ]

    with patch(
        "agents.llm_client.get_client",
        return_value=mock_client,
    ), patch("agents.llm_client.time.sleep"):

        result = generate_llm_response("Explain irrigation.")

    assert result == "Use efficient irrigation."
    assert mock_client.chat.completions.create.call_count == 2
