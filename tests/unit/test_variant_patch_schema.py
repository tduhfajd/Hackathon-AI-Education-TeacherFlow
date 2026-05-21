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


@pytest.mark.fast
def test_patch_variant_content_request_html_only() -> None:
    body = PatchVariantContentRequest(
        content_html="<p><strong>Задача</strong> 1)</p>",
    )
    assert "Задача" in body.content_html


@pytest.mark.fast
def test_patch_variant_content_request_missing_both_rejected() -> None:
    with pytest.raises(ValidationError):
        PatchVariantContentRequest(answer="1")
