# Session 17 — Serverless readiness

December 14, 2026. Local implementation and validation only; no AWS resources provisioned.

## Architecture

```mermaid
flowchart TD
    L[Local HTTP client] --> U[Uvicorn]
    C[Cloud HTTP client] --> G[API Gateway HTTP API]
    G --> H[Lambda / Mangum]
    U --> A[Shared FastAPI application]
    H --> A
    A --> W[WorkflowService]
    W --> R[StateRepository contract]
    R --> S[SQLite adapter - local]
    R --> D[DynamoDB adapter - AWS]
    S --> DB[(SQLite)]
    D --> DD[(DynamoDB)]
```

Local composition: nova.api:app. AWS composition: nova.lambda_handler.handler. The shared app factory has no import-time database initialization. The Lambda entry point requires NOVA_STATE_TABLE, uses boto3's environment/role configuration and never falls back to SQLite. Mangum adapts Lambda events to ASGI; lifespan is disabled because the current app does not require lifecycle hooks. Components can be reused in warm environments, but conversation state is external.

## Persistence

Proposed table nova-conversation-states, string partition key conversation_id, no sort key or secondary indexes. GetItem uses ConsistentRead=True; PutItem replaces the record. Missing items return None; errors propagate. State includes intent, order_id, pending_order_id, next_step and status. Strong reads do not prevent concurrent lost updates; writes remain last-write-wins. Resolve or explicitly control concurrency before deployment.

## Reproduce local validation

```bash
python -m pip install -r requirements-api.txt -r requirements-aws-dev.txt
python -m pytest -q
```

AWS runtime dependencies are in requirements-aws.txt; Moto is development-only. Full test collection requires API and AWS development dependencies. OpenAI SDK is imported only when the optional extractor executes, and is not required for the default demo. Deployment packaging must include API runtime dependencies, AWS runtime dependencies and the nova package including web assets. Final packaging/runtime selection remains pending.

## Evidence

Codespaces baseline: 245 tests. User-run result at 982ce22: 270 passed, 1 warning in 4.68s (December 14, 2026). Known Starlette/HTTPX deprecation warning.

- 12 DynamoDB repository tests: CRUD subset, isolation, round trips, strong read flag and error propagation.
- 3 repository injection tests: injected state, no SQLite initialization, independent services resume.
- 3 app factory tests: import side effects, local entry compatibility, injected service.
- 7 Lambda tests: missing/blank configuration, health, chat persistence, independent handlers, invalid request, no SQLite file.

Moto and synthetic HTTP API v2 events exercise real application code and Mangum locally. They do not establish actual AWS behavior, IAM permissions, deployment packaging or cold-start performance. Health is liveness only.

## Next session

SAM template, runtime and packaging validation, least-privilege IAM, protected access, regional cost verification and controlled deployment. No public unrestricted endpoint. Resolve or constrain concurrent conversation writes, plan retention and teardown. Default demo remains deterministic with lexical policy retrieval and fictional orders; no real returns or production-readiness claim.
