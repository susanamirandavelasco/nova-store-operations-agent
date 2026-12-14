"""DynamoDB repository contract tests; no live AWS calls."""
from unittest.mock import Mock

import boto3
from botocore.exceptions import ClientError
from moto import mock_aws
import pytest

from nova.dynamodb_repository import DynamoDBStateRepository
from nova.workflow import NovaState, Status, Step


@pytest.fixture
def table(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "testing")
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")
    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        yield dynamodb.create_table(
            TableName="nova-conversation-states",
            KeySchema=[{"AttributeName": "conversation_id", "KeyType": "HASH"}],
            AttributeDefinitions=[
                {"AttributeName": "conversation_id", "AttributeType": "S"}
            ],
            BillingMode="PAY_PER_REQUEST",
        )


def test_save_new_state(table):
    DynamoDBStateRepository(table).save("conv-1", NovaState())
    item = table.get_item(Key={"conversation_id": "conv-1"})["Item"]
    assert item["intent"] == "UNKNOWN"
    assert item["next_step"] == "UNDERSTAND"
    assert item["status"] == "ACTIVE"


def test_load_existing_state(table):
    table.put_item(Item={
        "conversation_id": "conv-1",
        "intent": "RETURN_REQUEST",
        "next_step": "ASK_FOR_ORDER_DETAILS",
        "status": "ACTIVE",
        "pending_order_id": "83921",
    })
    assert DynamoDBStateRepository(table).load("conv-1") == NovaState(
        intent="RETURN_REQUEST",
        next_step=Step.ASK_FOR_ORDER_DETAILS,
        pending_order_id="83921",
    )


def test_missing_conversation_returns_none(table):
    assert DynamoDBStateRepository(table).load("missing") is None


def test_update_existing_state(table):
    repository = DynamoDBStateRepository(table)
    repository.save("conv-1", NovaState(pending_order_id="83921"))
    updated = NovaState(
        intent="RETURN_REQUEST", order_id="83921",
        next_step=Step.ASK_FOR_PRODUCT_CONDITION,
    )
    repository.save("conv-1", updated)
    assert repository.load("conv-1") == updated
    assert table.scan()["Count"] == 1


def test_conversations_are_isolated(table):
    repository = DynamoDBStateRepository(table)
    first = NovaState(pending_order_id="83921")
    second = NovaState(pending_order_id="65042")
    repository.save("conv-1", first)
    repository.save("conv-2", second)
    updated = NovaState(order_id="83921", next_step=Step.ASK_FOR_PRODUCT_CONDITION)
    repository.save("conv-1", updated)
    assert repository.load("conv-1") == updated
    assert repository.load("conv-2") == second


def test_load_requests_strong_consistency():
    table = Mock()
    table.get_item.return_value = {}
    assert DynamoDBStateRepository(table).load("conv-1") is None
    table.get_item.assert_called_once_with(
        Key={"conversation_id": "conv-1"}, ConsistentRead=True,
    )


@pytest.mark.parametrize("state", [
    NovaState(),
    NovaState(intent="RETURN_REQUEST", order_id="83921",
              next_step=Step.ASK_FOR_PRODUCT_CONDITION, status=Status.SUSPENDED),
    NovaState(intent="RETURN_REQUEST", pending_order_id="65042",
              next_step=Step.ASK_FOR_ORDER_DETAILS),
    NovaState(status=Status.CANCELLED, next_step=Step.NONE),
])
def test_round_trip_preserves_state_and_types(table, state):
    DynamoDBStateRepository(table).save("conv-1", state)
    loaded = DynamoDBStateRepository(table).load("conv-1")
    assert loaded == state
    assert isinstance(loaded.next_step, Step)
    assert isinstance(loaded.status, Status)


@pytest.mark.parametrize("operation, sdk_method", [
    ("load", "get_item"),
    ("save", "put_item"),
])
def test_access_denied_propagates(operation, sdk_method):
    table = Mock()
    error = ClientError(
        {"Error": {"Code": "AccessDeniedException", "Message": "Denied"}},
        sdk_method,
    )
    getattr(table, sdk_method).side_effect = error
    repository = DynamoDBStateRepository(table)
    with pytest.raises(ClientError) as caught:
        if operation == "load":
            repository.load("conv-1")
        else:
            repository.save("conv-1", NovaState())
    assert caught.value is error
