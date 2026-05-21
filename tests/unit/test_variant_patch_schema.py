"""Schema smoke for variant content patch request."""

import pytest
from pydantic import ValidationError

from apps.api.routes.variants import PatchVariantContentRequest


@pytest.mark.fast
def test_patch_variant_content_request_valid() -> None:
    body = PatchVariantContentRequest(content="Найдите 2/5 от 40.", answer="16")
    assert body.content.startswith("Найдите")


@pytest.mark.fast
def test_patch_variant_content_request_empty_rejected() -> None:
    with pytest.raises(ValidationError):
        PatchVariantContentRequest(content="")
