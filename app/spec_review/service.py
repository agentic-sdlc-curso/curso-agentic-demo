"""Review of a specification with a model of Amazon Bedrock (story H6)."""

import json
import re

from app.spec_review.models import ConverseClient, SpecReview, SpecReviewError

SYSTEM_PROMPT = (
    "You review software specifications. Reply ONLY with a JSON object with two keys: "
    '"ambiguities" (a list of strings: statements that are ambiguous or incomplete) and '
    '"suggested_tests" (a list of strings: test cases the specification is missing). '
    "Write the items in the language of the specification. Do not add any other text."
)
MAX_TOKENS = 2000

_CODE_BLOCK = re.compile(r"^```(?:json)?\s*\n(.*)\n```$", re.DOTALL)


def review_spec(spec_markdown: str, client: ConverseClient, model_id: str) -> SpecReview:
    """Send the specification to the model and return its ambiguities and suggested tests."""
    if not spec_markdown.strip():
        raise SpecReviewError("The specification is empty")
    try:
        response = client.converse(
            modelId=model_id,
            system=[{"text": SYSTEM_PROMPT}],
            messages=[{"role": "user", "content": [{"text": spec_markdown}]}],
            inferenceConfig={"maxTokens": MAX_TOKENS, "temperature": 0},
        )
    except Exception as error:
        # Only the error type: the message must never include the specification.
        raise SpecReviewError(f"The model call failed ({type(error).__name__})") from error
    return _parse_review(_response_text(response))


def _response_text(response: object) -> str:
    """Return the text of the first content block that has one (reasoning blocks are skipped)."""
    output = response.get("output") if isinstance(response, dict) else None
    message = output.get("message") if isinstance(output, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    for block in content if isinstance(content, list) else []:
        if isinstance(block, dict) and "text" in block:
            text = block["text"]
            if isinstance(text, str):
                return text
            break
    raise SpecReviewError("The model response has no text")


def _parse_review(text: str) -> SpecReview:
    """Parse the model text (optionally inside a Markdown code block) into a SpecReview."""
    stripped = text.strip()
    block = _CODE_BLOCK.match(stripped)
    try:
        data = json.loads(block.group(1) if block else stripped)
    except json.JSONDecodeError as error:
        raise SpecReviewError("The model response is not valid JSON") from error
    if not isinstance(data, dict):
        raise SpecReviewError("The model response is not a JSON object")
    return {
        "ambiguities": _string_list(data, "ambiguities"),
        "suggested_tests": _string_list(data, "suggested_tests"),
    }


def _string_list(data: dict[str, object], key: str) -> list[str]:
    value = data.get(key)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise SpecReviewError(f"The model response has no list of strings in '{key}'")
    return [item for item in value if isinstance(item, str)]
