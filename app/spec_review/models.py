"""Types of the specification review: the injected model client, the result and its error."""

from collections.abc import Mapping, Sequence
from typing import Protocol, TypedDict


class ConverseClient(Protocol):
    """The part of an Amazon Bedrock Runtime client that review_spec uses (Converse API).

    A boto3 ``bedrock-runtime`` client fits this shape. The tests use a fake one,
    so they make no real calls and have no cost.
    """

    def converse(
        self,
        *,
        modelId: str,
        system: Sequence[Mapping[str, str]],
        messages: Sequence[Mapping[str, object]],
        inferenceConfig: Mapping[str, int | float],
    ) -> Mapping[str, object]: ...


class SpecReview(TypedDict):
    """Result of reviewing a specification."""

    ambiguities: list[str]
    suggested_tests: list[str]


class SpecReviewError(Exception):
    """The specification could not be reviewed (empty input, failed call or invalid answer)."""
