"""Tests of story H6: review_spec with a fake Bedrock client (no real calls, no cost)."""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import pytest

from app.spec_review.models import SpecReviewError
from app.spec_review.service import review_spec

MODEL_ID = "test.model-v1:0"
SPEC = "# H2 · List requests\n\nThe list is sorted by date.\n"


@dataclass
class ConverseCall:
    """Arguments of one call to converse."""

    model_id: str
    system: Sequence[Mapping[str, str]]
    messages: Sequence[Mapping[str, object]]
    inference_config: Mapping[str, int | float]


class AccessDeniedError(Exception):
    """Stands in for the error boto3 raises when the identity lacks permissions."""


class FakeConverseClient:
    """Fake Bedrock Runtime client: records calls and returns a prepared answer or raises."""

    def __init__(
        self, response: Mapping[str, object] | None = None, error: Exception | None = None
    ) -> None:
        self.response: Mapping[str, object] = response if response is not None else {}
        self.error = error
        self.calls: list[ConverseCall] = []

    def converse(
        self,
        *,
        modelId: str,
        system: Sequence[Mapping[str, str]],
        messages: Sequence[Mapping[str, object]],
        inferenceConfig: Mapping[str, int | float],
    ) -> Mapping[str, object]:
        self.calls.append(ConverseCall(modelId, system, messages, inferenceConfig))
        if self.error is not None:
            raise self.error
        return self.response


def answer(text: str) -> Mapping[str, object]:
    """Build a Converse API response whose model text is `text`."""
    return {"output": {"message": {"role": "assistant", "content": [{"text": text}]}}}


VALID = {"ambiguities": ["Sort order?", "Date format?"], "suggested_tests": ["Empty list"]}


def valid_client() -> FakeConverseClient:
    return FakeConverseClient(answer(json.dumps(VALID)))


def test_c1_calls_the_model_once_with_model_id_and_the_unchanged_spec() -> None:
    client = valid_client()
    review_spec(SPEC, client, MODEL_ID)
    assert len(client.calls) == 1
    call = client.calls[0]
    assert call.model_id == MODEL_ID
    assert call.messages == [{"role": "user", "content": [{"text": SPEC}]}]


def test_c2_system_prompt_asks_for_both_keys() -> None:
    client = valid_client()
    review_spec(SPEC, client, MODEL_ID)
    system = client.calls[0].system
    assert len(system) == 1
    assert "ambiguities" in system[0]["text"]
    assert "suggested_tests" in system[0]["text"]


def test_c3_inference_config_limits_tokens_and_temperature() -> None:
    client = valid_client()
    review_spec(SPEC, client, MODEL_ID)
    assert client.calls[0].inference_config == {"maxTokens": 2000, "temperature": 0}


def test_c4_returns_both_lists_in_order_and_ignores_extra_keys() -> None:
    data = {**VALID, "summary": "Not part of the result"}
    client = FakeConverseClient(answer(json.dumps(data)))
    assert review_spec(SPEC, client, MODEL_ID) == VALID


def test_c5_accepts_empty_lists() -> None:
    client = FakeConverseClient(answer('{"ambiguities": [], "suggested_tests": []}'))
    assert review_spec(SPEC, client, MODEL_ID) == {"ambiguities": [], "suggested_tests": []}


@pytest.mark.parametrize("opening", ["```json\n", "```\n"])
def test_c6_accepts_json_inside_a_markdown_code_block(opening: str) -> None:
    client = FakeConverseClient(answer(f"{opening}{json.dumps(VALID)}\n```"))
    assert review_spec(SPEC, client, MODEL_ID) == VALID


def test_c7_rejects_text_that_is_not_json() -> None:
    client = FakeConverseClient(answer("The specification looks fine to me."))
    with pytest.raises(SpecReviewError):
        review_spec(SPEC, client, MODEL_ID)


@pytest.mark.parametrize(
    "text",
    [
        "[]",
        '{"suggested_tests": []}',
        '{"ambiguities": []}',
        '{"ambiguities": "none", "suggested_tests": []}',
        '{"ambiguities": [], "suggested_tests": ["Empty list", 3]}',
    ],
)
def test_c8_rejects_incomplete_json(text: str) -> None:
    client = FakeConverseClient(answer(text))
    with pytest.raises(SpecReviewError):
        review_spec(SPEC, client, MODEL_ID)


def test_c9_uses_the_first_text_block_after_reasoning() -> None:
    reasoning = {"reasoningContent": {"reasoningText": {"text": "[REDACTED]"}}}
    response = {"output": {"message": {"content": [reasoning, {"text": json.dumps(VALID)}]}}}
    client = FakeConverseClient(response)
    assert review_spec(SPEC, client, MODEL_ID) == VALID


@pytest.mark.parametrize(
    "response",
    [
        {},
        {"output": {"message": {"content": []}}},
        {"output": {"message": {"content": [{"reasoningContent": {}}]}}},
        {"output": {"message": {"content": [{"text": 42}]}}},
    ],
)
def test_c10_rejects_a_response_without_text(response: Mapping[str, object]) -> None:
    client = FakeConverseClient(response)
    with pytest.raises(SpecReviewError):
        review_spec(SPEC, client, MODEL_ID)


def test_c11_wraps_a_failed_call_without_leaking_the_spec() -> None:
    original = AccessDeniedError("User is not authorized to perform: bedrock:InvokeModel")
    client = FakeConverseClient(error=original)
    with pytest.raises(SpecReviewError) as raised:
        review_spec(SPEC, client, MODEL_ID)
    assert raised.value.__cause__ is original
    assert SPEC.strip() not in str(raised.value)
    assert "List requests" not in str(raised.value)


@pytest.mark.parametrize("spec", ["", "   \n\t"])
def test_c12_rejects_an_empty_spec_without_calling_the_model(spec: str) -> None:
    client = valid_client()
    with pytest.raises(SpecReviewError):
        review_spec(spec, client, MODEL_ID)
    assert client.calls == []
