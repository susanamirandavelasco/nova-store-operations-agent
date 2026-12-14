"""Verify explicit repository injection and simulated durable state."""
from unittest.mock import patch

import boto3
from moto import mock_aws

from nova.__main__ import build_service
from nova.dynamodb_repository import DynamoDBStateRepository
from nova.repository import InMemoryStateRepository
from nova.workflow import Step


def test_build_service_uses_injected_repository():
    repository = InMemoryStateRepository()
    service = build_service(demo=True, repository=repository)
    _, state = service.handle_message("conv-1", "Quiero devolver unos audífonos")
    assert state.next_step == Step.ASK_FOR_ORDER_ID
    assert repository.load("conv-1") == state


def test_injected_repository_does_not_initialize_sqlite():
    with patch("nova.__main__.SQLiteStateRepository") as sqlite:
        build_service(demo=True, repository=InMemoryStateRepository())
        sqlite.assert_not_called()


def test_independent_services_resume_conversation(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "testing")
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")
    with mock_aws():
        first_resource = boto3.resource("dynamodb", region_name="us-east-1")
        table = first_resource.create_table(
            TableName="nova-conversation-states",
            KeySchema=[{"AttributeName": "conversation_id", "KeyType": "HASH"}],
            AttributeDefinitions=[
                {"AttributeName": "conversation_id", "AttributeType": "S"}
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        first = build_service(
            demo=True, repository=DynamoDBStateRepository(table),
        )
        _, state = first.handle_message("conv-1", "Quiero devolver unos audífonos")
        assert state.next_step == Step.ASK_FOR_ORDER_ID

        second_resource = boto3.resource("dynamodb", region_name="us-east-1")
        second_repository = DynamoDBStateRepository(
            second_resource.Table("nova-conversation-states"),
        )
        second = build_service(demo=True, repository=second_repository)
        _, resumed = second.handle_message("conv-1", "83921")
        assert resumed.next_step == Step.ASK_FOR_ORDER_DETAILS
        assert resumed.pending_order_id == "83921"
        assert resumed.order_id is None
        assert second_repository.load("conv-1") == resumed
