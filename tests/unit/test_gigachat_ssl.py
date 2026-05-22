"""SSL verify path resolution for GigaChatClient."""

from __future__ import annotations

from pathlib import Path

import pytest

from apps.api.llm import gigachat_client as gc


def test_resolve_ssl_verify_empty_uses_default() -> None:
    assert gc._resolve_ssl_verify("") is True


def test_resolve_ssl_verify_relative_repo_cert(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cert = tmp_path / "infra" / "certs" / "test_ca.crt"
    cert.parent.mkdir(parents=True)
    cert.write_text("dummy", encoding="utf-8")
    monkeypatch.setattr(gc, "_REPO_ROOT", tmp_path)
    assert gc._resolve_ssl_verify("./infra/certs/test_ca.crt") == str(cert)


def test_resolve_ssl_verify_missing_falls_back_to_system(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gc, "_REPO_ROOT", Path("/nonexistent-repo"))
    fake_system = Path("/tmp/fake-ca-bundle.crt")
    fake_system.write_text("dummy", encoding="utf-8")
    monkeypatch.setattr(gc, "_SYSTEM_CA_BUNDLE", fake_system)
    assert gc._resolve_ssl_verify("./infra/certs/missing.crt") == str(fake_system)
    fake_system.unlink()


def test_gigachat_client_init_resolves_missing_bundle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "dGVzdDp0ZXN0")
    monkeypatch.setenv("GIGACHAT_CA_BUNDLE", "./infra/certs/does-not-exist.crt")
    monkeypatch.setattr(gc, "_REPO_ROOT", Path("/nonexistent-repo"))
    fake_system = Path("/tmp/fake-ca-bundle-client.crt")
    fake_system.write_text("dummy", encoding="utf-8")
    monkeypatch.setattr(gc, "_SYSTEM_CA_BUNDLE", fake_system)
    client = gc.GigaChatClient()
    assert client.ca_bundle == str(fake_system)
    fake_system.unlink()
