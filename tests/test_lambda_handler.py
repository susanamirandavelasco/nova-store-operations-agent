"""Exercise the real Mangum adapter with simulated HTTP API v2 events."""
import importlib
import json
import sys
from types import SimpleNamespace
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws


def event(path, method="GET", payload=None):
    return {
        "version": "2.0",
        "routeKey": "$default",
        "rawPath": path,
        "rawQueryString": "",
        "headers": {"host": "example.execute-api.us-east-1.amazonaws.com",
                    "content-type": "application/json"},
        "requestContext": {
            "stage": "$default",
            "http": {"method": method, "path": path, "protocol": "HTTP/1.1",
                     "sourceIp": "127.0.0.1", "userAgent": "pytest"},
        },
        "body": json.dumps(payload) if payload is not None else None,
        "isBase64Encoded": False,
    }


def invoke(handler, path, method="GET", payload=None):
    return handler(event(path, method, payload),
                   SimpleNamespace(aws_request_id="test-request"))


@pytest.fixture
def fresh_import():
    name = "nova.lambda_handler"
    sys.modules.pop(name, None)
    yield lambda: importlib.import_module(name)
    sys.modules.pop(name, None)


@pytest.fixture
def cloud(monkeypatch, tmp_path, fresh_import):
    for key in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        monkeypatch.setenv(key, "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")
    monkeypatch.setenv("NOVA_STATE_TABLE", "nova-conversation-states")
    db_path = tmp_path / "unexpected.sqlite3"
    monkeypatch.setenv("NOVA_DB_PATH", str(db_path))
    with mock_aws():
        table = boto3.resource("dynamodb").create_table(
            TableName="nova-conversation-states",
            KeySchema=[{"AttributeName": "conversation_id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "conversation_id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        module = fresh_import()
        yield module, table, db_path


@pytest.mark.parametrize("value", [None, "   "])
def test_missing_or_blank_configuration(monkeypatch, fresh_import, value):
    if value is None:
        monkeypatch.delenv("NOVA_STATE_TABLE", raising=False)
    else:
        monkeypatch.setenv("NOVA_STATE_TABLE", value)
    with patch("boto3.resource") as resource:
        with pytest.raises(RuntimeError, match="NOVA_STATE_TABLE must be configured"):
            fresh_import()
        resource.assert_not_called()


def test_health_event(cloud):
    module, _, _ = cloud
    response = invoke(module.handler, "/health")
    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"status": "ok"}


def test_chat_event_persists_state(cloud):
    module, table, _ = cloud
    response = invoke(module.handler, "/chat", "POST", {
        "conversation_id": "cloud-chat", "message": "Quiero devolver unos audífonos",
    })
    assert response["statusCode"] == 200
    assert json.loads(response["body"])["next_step"] == "ASK_FOR_ORDER_ID"
    item = table.get_item(Key={"conversation_id": "cloud-chat"})["Item"]
    assert item["next_step"] == "ASK_FOR_ORDER_ID"


def test_independent_handlers_resume_conversation(cloud):
    module, _, _ = cloud
    first = invoke(module.handler, "/chat", "POST", {
        "conversation_id": "resume", "message": "Quiero devolver unos audífonos",
    })
    assert first["statusCode"] == 200
    second = invoke(module.build_handler(), "/chat", "POST", {
        "conversation_id": "resume", "message": "83921",
    })
    assert second["statusCode"] == 200
    assert json.loads(second["body"])["next_step"] == "ASK_FOR_ORDER_DETAILS"


def test_invalid_chat_event(cloud):
    module, _, _ = cloud
    response = invoke(module.handler, "/chat", "POST", {"conversation_id": "invalid"})
    assert response["statusCode"] == 422


def test_cloud_does_not_create_sqlite(cloud):
    module, _, db_path = cloud
    response = invoke(module.handler, "/chat", "POST", {
        "conversation_id": "no-sqlite", "message": "Quiero devolver unos audífonos",
    })
    assert response["statusCode"] == 200
    assert not db_path.exists()
