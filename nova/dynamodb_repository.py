"""DynamoDB adapter for Nova conversation state."""
from nova.workflow import NovaState, Status, Step


class DynamoDBStateRepository:
    """Persist state in an injected boto3 Table; concurrent writes are last-write-wins."""

    def __init__(self, table) -> None:
        self.table = table

    def load(self, conversation_id: str) -> NovaState | None:
        response = self.table.get_item(
            Key={"conversation_id": conversation_id},
            ConsistentRead=True,
        )
        item = response.get("Item")
        if item is None:
            return None
        return NovaState(
            intent=item["intent"],
            order_id=item.get("order_id"),
            next_step=Step(item["next_step"]),
            status=Status(item["status"]),
            pending_order_id=item.get("pending_order_id"),
        )

    def save(self, conversation_id: str, state: NovaState) -> None:
        self.table.put_item(
            Item={
                "conversation_id": conversation_id,
                "intent": state.intent,
                "order_id": state.order_id,
                "next_step": state.next_step.value,
                "status": state.status.value,
                "pending_order_id": state.pending_order_id,
            }
        )
