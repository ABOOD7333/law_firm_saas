import hashlib
import hmac
import json

from fastapi.testclient import TestClient

import main


def test_deploy_webhook_rejects_missing_signature(monkeypatch):
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", "test-webhook-secret-32-bytes-long")
    response = TestClient(main.app).post(
        "/api/v1/deploy-webhook",
        content=b'{"ref":"refs/heads/main"}',
        headers={"X-GitHub-Event": "push"},
    )
    assert response.status_code == 403


def test_deploy_webhook_fails_closed_when_secret_is_unset(monkeypatch):
    monkeypatch.delenv("GITHUB_WEBHOOK_SECRET", raising=False)
    response = TestClient(main.app).post(
        "/api/v1/deploy-webhook",
        content=b'{"ref":"refs/heads/main"}',
        headers={
            "X-GitHub-Event": "push",
            "X-Hub-Signature-256": "sha256=" + ("0" * 64),
        },
    )
    assert response.status_code == 503


def test_deploy_webhook_ignores_signed_non_main_push(monkeypatch):
    secret = "test-webhook-secret-32-bytes-long"
    body = json.dumps({"ref": "refs/heads/feature"}).encode()
    signature = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)
    response = TestClient(main.app).post(
        "/api/v1/deploy-webhook",
        content=body,
        headers={
            "X-GitHub-Event": "push",
            "X-Hub-Signature-256": signature,
        },
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Push ignored"
