"""Real call to Amazon Bedrock with review_spec (trainer demo; needs AWS access).

Not part of the tests: it makes a real call and has a (small) cost.

Before running it:
  1. `aws login` (temporary credentials; never access keys in the repository).
  2. `.venv\\Scripts\\python -m pip install "boto3[crt]"` (only on the trainer's machine;
     the [crt] extra is required to use the credentials of `aws login`).

Usage (from the repository root):
  .venv\\Scripts\\python -m scripts.demo_bedrock docs\\specs\\H2.md

Optional environment variables: BEDROCK_REGION (default eu-south-2) and
BEDROCK_MODEL_ID (default eu.amazon.nova-2-lite-v1:0).
"""

import json
import os
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

import boto3

from app.spec_review.models import ConverseClient, SpecReviewError
from app.spec_review.service import review_spec

REGION = os.environ.get("BEDROCK_REGION", "eu-south-2")
MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "eu.amazon.nova-2-lite-v1:0")


class UsageLoggingClient:
    """Wraps the real client and prints the tokens of each call (same shape as ConverseClient)."""

    def __init__(self, inner: ConverseClient) -> None:
        self.inner = inner

    def converse(
        self,
        *,
        modelId: str,
        system: Sequence[Mapping[str, str]],
        messages: Sequence[Mapping[str, object]],
        inferenceConfig: Mapping[str, int | float],
    ) -> Mapping[str, object]:
        response = self.inner.converse(
            modelId=modelId, system=system, messages=messages, inferenceConfig=inferenceConfig
        )
        print(f"Model: {modelId} · Region: {REGION}")
        print(f"Usage: {response.get('usage')}")
        return response


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python -m scripts.demo_bedrock <specification.md>")
        return 2
    spec = Path(sys.argv[1]).read_text(encoding="utf-8")
    client = UsageLoggingClient(boto3.client("bedrock-runtime", region_name=REGION))
    try:
        review = review_spec(spec, client, MODEL_ID)
    except SpecReviewError as error:
        print(f"Error: {error} · Cause: {error.__cause__}")
        return 1
    print(json.dumps(review, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
