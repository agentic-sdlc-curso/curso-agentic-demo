"""Review of a specification with a model of Amazon Bedrock (story H6)."""

import json
import re
from collections.abc import Mapping

from app.spec_review.models import ConverseClient, SpecReview, SpecReviewError

_SYSTEM_PROMPT = (
    "You review software specifications written in Markdown. "
    "Find the ambiguities in the specification and suggest tests that would verify it. "
    "Answer only with a JSON object with exactly two keys: "
    '"ambiguities" (a list of strings) and "suggested_tests" (a list of strings). '
    "Do not add any other text."
)
_INFERENCE_CONFIG = {"maxTokens": 2000, "temperature": 0}
_CODE_FENCE = re.compile(r"^```(?:json)?[ \t]*\n?(.*?)\s*```$", re.DOTALL)


def review_spec(spec_markdown: str, client: ConverseClient, model_id: str) -> SpecReview:
    """Send the specification to the model and return its ambiguities and suggested tests."""
    if not spec_markdown.strip():
        raise SpecReviewError("The specification is empty")
    try:
        response = client.converse(
            modelId=model_id,
            system=[{"text": _SYSTEM_PROMPT}],
            messages=[{"role": "user", "content": [{"text": spec_markdown}]}],
            inferenceConfig=_INFERENCE_CONFIG,
        )
    except Exception as exc:
        raise SpecReviewError(f"The model call failed ({type(exc).__name__})") from exc
    return _parse_review(_first_text(response))


def _first_text(response: Mapping[str, object]) -> str:
    """Return the first content block of the answer that has a text."""
    output = response.get("output")
    message = output.get("message") if isinstance(output, Mapping) else None
    content = message.get("content") if isinstance(message, Mapping) else None
    if not isinstance(content, list):
        raise SpecReviewError("The model answer has no content")
    for block in content:
        if isinstance(block, Mapping) and "text" in block:
            text = block["text"]
            if isinstance(text, str):
                return text
            break
    raise SpecReviewError("The model answer has no text")


def _parse_review(text: str) -> SpecReview:
    stripped = text.strip()
    fenced = _CODE_FENCE.match(stripped)
    payload = fenced.group(1) if fenced else stripped
    try:
        data: object = json.loads(payload)
    except ValueError as exc:
        raise SpecReviewError("The model answer is not valid JSON") from exc
    if not isinstance(data, dict):
        raise SpecReviewError("The model answer is not a JSON object")
    return {
        "ambiguities": _string_list(data.get("ambiguities"), "ambiguities"),
        "suggested_tests": _string_list(data.get("suggested_tests"), "suggested_tests"),
    }


def _string_list(value: object, key: str) -> list[str]:
    if not isinstance(value, list):
        raise SpecReviewError(f"The model answer has no list '{key}'")
    items: list[str] = []
    for item in value:
        if not isinstance(item, str):
            raise SpecReviewError(f"The list '{key}' must contain only texts")
        items.append(item)
    return items
