"""Review of a specification with a model of Amazon Bedrock (story H6)."""

from app.spec_review.models import ConverseClient, SpecReview


def review_spec(spec_markdown: str, client: ConverseClient, model_id: str) -> SpecReview:
    """Send the specification to the model and return its ambiguities and suggested tests."""
    raise NotImplementedError("H6: implement review_spec following docs/specs/H6.md")
