import json
from unittest.mock import MagicMock, patch

import httpx2
import pytest
from google.genai import errors

from app.vision import recognize_food


KNOWN_FOODS = [
    {"name": "Nasi Goreng", "slug": "nasi-goreng"},
]

VALID_RESPONSE = json.dumps({
    "best_match_slug": "nasi-goreng",
    "confidence": 0.9,
    "alternatives": [],
    "reasoning": "Terlihat seperti nasi goreng.",
})


def make_response(text=VALID_RESPONSE, finish_reason="STOP"):
    response = MagicMock()
    response.text = text

    candidate = MagicMock()
    candidate.finish_reason = finish_reason

    response.candidates = [candidate]
    response.prompt_feedback = None

    return response


def make_api_error(error_class, code, message):
    return error_class(
        code=code,
        response_json={"error": {"message": message}},
        response=None,
    )


@patch("app.vision.time.sleep")
@patch("app.vision.genai.Client")
def test_503_retries_once_then_succeeds(mock_client, mock_sleep):
    instance = mock_client.return_value
    instance.models.generate_content.side_effect = [
        make_api_error(errors.ServerError, 503, "Unavailable"),
        make_response(),
    ]

    result = recognize_food(b"image", "image/jpeg", KNOWN_FOODS)

    assert result["best_match_slug"] == "nasi-goreng"
    assert instance.models.generate_content.call_count == 2
    mock_sleep.assert_called_once()


@patch("app.vision.time.sleep")
@patch("app.vision.genai.Client")
def test_503_stops_after_one_retry(mock_client, mock_sleep):
    instance = mock_client.return_value
    error = make_api_error(errors.ServerError, 503, "Unavailable")
    instance.models.generate_content.side_effect = [error, error]

    with pytest.raises(errors.ServerError):
        recognize_food(b"image", "image/jpeg", KNOWN_FOODS)

    assert instance.models.generate_content.call_count == 2
    mock_sleep.assert_called_once()


@patch("app.vision.time.sleep")
@patch("app.vision.genai.Client")
def test_timeout_retries_once_then_succeeds(mock_client, mock_sleep):
    instance = mock_client.return_value
    instance.models.generate_content.side_effect = [
        httpx2.ReadTimeout("Request timed out"),
        make_response(),
    ]

    result = recognize_food(b"image", "image/jpeg", KNOWN_FOODS)

    assert result["best_match_slug"] == "nasi-goreng"
    assert instance.models.generate_content.call_count == 2
    mock_sleep.assert_called_once()


@patch("app.vision.time.sleep")
@patch("app.vision.genai.Client")
def test_timeout_stops_after_one_retry(mock_client, mock_sleep):
    instance = mock_client.return_value
    error = httpx2.ReadTimeout("Request timed out")
    instance.models.generate_content.side_effect = [error, error]

    with pytest.raises(httpx2.TimeoutException):
        recognize_food(b"image", "image/jpeg", KNOWN_FOODS)

    assert instance.models.generate_content.call_count == 2
    mock_sleep.assert_called_once()


@patch("app.vision.time.sleep")
@patch("app.vision.genai.Client")
def test_429_does_not_retry(mock_client, mock_sleep):
    instance = mock_client.return_value
    error = make_api_error(errors.ClientError, 429, "Quota exhausted")
    instance.models.generate_content.side_effect = [error]

    with pytest.raises(errors.ClientError):
        recognize_food(b"image", "image/jpeg", KNOWN_FOODS)

    assert instance.models.generate_content.call_count == 1
    mock_sleep.assert_not_called()


@pytest.mark.parametrize(
    "raw_text",
    [
        "",
        "not valid json",
        "[]",
        '"plain text"',
        "null",
    ],
)
@patch("app.vision.genai.Client")
def test_invalid_or_non_object_json_returns_empty_result(mock_client, raw_text):
    instance = mock_client.return_value
    instance.models.generate_content.return_value = make_response(raw_text)

    result = recognize_food(b"image", "image/jpeg", KNOWN_FOODS)

    assert result["best_match_slug"] is None
    assert result["confidence"] == 0.0
    assert result["alternatives"] == []


@pytest.mark.parametrize(
    "finish_reason",
    [
        "SAFETY",
        "BLOCKLIST",
        "PROHIBITED_CONTENT",
        "IMAGE_SAFETY",
        "IMAGE_PROHIBITED_CONTENT",
    ],
)
@patch("app.vision.genai.Client")
def test_blocked_response_returns_empty_result(mock_client, finish_reason):
    instance = mock_client.return_value
    instance.models.generate_content.return_value = make_response(
        finish_reason=finish_reason
    )

    result = recognize_food(b"image", "image/jpeg", KNOWN_FOODS)

    assert result["best_match_slug"] is None
    assert result["confidence"] == 0.0
    assert result["alternatives"] == []
