"""Unit tests for DEMO_MODE canned fixtures."""

import pytest

from apps.api.demo.fixtures import load_demo_fixture


@pytest.mark.fast
def test_load_demo_fixture_m01() -> None:
    payload = load_demo_fixture("m01")
    assert payload.profile.subject == "math"
    assert len(payload.variants.variants) == 3
    assert payload.decisions[0].decision == "keep"


@pytest.mark.fast
def test_load_demo_fixture_e01() -> None:
    payload = load_demo_fixture("e01")
    assert payload.profile.subject == "english"
    assert len(payload.variants.variants) == 3


@pytest.mark.fast
def test_load_demo_fixture_missing() -> None:
    with pytest.raises(FileNotFoundError):
        load_demo_fixture("unknown")
