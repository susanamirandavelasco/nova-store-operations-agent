"""AWS Lambda entry point for Nova's fictional return demo."""
import os

import boto3
from mangum import Mangum

from nova.__main__ import build_service
from nova.app_factory import create_app
from nova.dynamodb_repository import DynamoDBStateRepository


def build_handler() -> Mangum:
    """Compose the AWS application without falling back to local storage."""
    table_name = os.environ.get("NOVA_STATE_TABLE", "").strip()
    if not table_name:
        raise RuntimeError("NOVA_STATE_TABLE must be configured")

    table = boto3.resource("dynamodb").Table(table_name)
    repository = DynamoDBStateRepository(table)
    service = build_service(demo=True, repository=repository)
    app = create_app(service)
    return Mangum(app, lifespan="off")


handler = build_handler()
