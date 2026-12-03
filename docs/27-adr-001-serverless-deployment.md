# ADR-001 — AWS Serverless Deployment Strategy

Date: 2026-12-03
Status: Accepted architecture direction; implementation and detailed security design pending.

## Context

Nova V1 is a validated local portfolio application (245 passing tests at 535b640, seven manually validated Docker scenarios). The goal is to learn a production-like delivery lifecycle, not operate a permanent public service. The developer has an existing AWS account, no promotional credits reported, and a monthly USD 0.01 budget alert. Usage is intermittent; target spend is near zero, with small incidental charges acceptable.

## Decision

Use AWS Lambda, API Gateway HTTP API, DynamoDB, CloudWatch, IAM and AWS SAM/CloudFormation. Adapt FastAPI with Mangum and retain the existing web UI initially. Keep SQLite for local execution and implement a separate DynamoDB StateRepository adapter. Use GitHub Actions for CI and manually triggered continuous delivery with temporary AWS credentials via OIDC.

## Alternatives

- EC2 + Docker: high reuse, but server administration and compute/storage costs; less aligned with the learning goal.
- ECS Fargate: container reuse and managed compute, but additional registry, networking and persistence considerations.
- Lambda + DynamoDB: selected for intermittent demand, deployment agility, reduced operational overhead and modular reuse. Requires runtime and persistence adaptations.
- IaC: SAM selected over Terraform and CDK for its focused serverless syntax and CloudFormation integration; not a general superiority claim.

## Target architecture

```mermaid
flowchart TD
    U[Authorized user] --> A[API Gateway HTTP API]
    A --> L[Lambda: Mangum + FastAPI + Web UI]
    L --> W[WorkflowService]
    W --> R[StateRepository]
    R --> D[DynamoDB]
    L --> C[CloudWatch]
    G[GitHub Actions] --> S[SAM / CloudFormation]
    S -. deploys .-> L
    S -. provisions .-> A
    S -. provisions .-> D
```

IAM least privilege applies to deployment and runtime roles. Authentication design is pending; do not expose an unrestricted endpoint. Default runtime remains deterministic with lexical policy retrieval; optional OpenAI integration is outside initial cloud scope.

## Consequences and open decisions

Cold starts, AWS dependency, packaging compatibility, state concurrency and conditional writes, retention, authentication, rollback mechanics and cost exposure require validation. Preserve the local regression suite. No real customer data or actual returns. No claim of production readiness.

## Cost and teardown

Planning assumptions, not a verified account-specific quote: Lambda recurring free allowance may cover low usage; DynamoDB provisioned capacity may qualify for recurring free allowance; HTTP API requests, S3 deployment artifacts, logs and transfer may incur charges. Confirm current regional pricing and account eligibility before provisioning. Avoid NAT gateways, provisioned Lambda concurrency and unnecessary paid services. Use minimal capacity, short log retention and bounded traffic. Keep existing budget alert; it is not a spending cap and billing can lag.

Illustrative HTTP API estimate at USD 1 per million requests: 1,000 requests = USD 0.001, excluding other services. Region and actual rates pending verification.

Deploy only on demand. Delete the SAM stack after exercises, verify CloudFormation deletion and check for residual S3 artifacts/buckets, log groups, retained tables, versions and other separately managed resources. Delete only Nova-owned resources; preserve shared infrastructure. Explicitly decide whether to retain fictional state before teardown. Review billing again after reporting delay.

Official pricing references: https://aws.amazon.com/lambda/pricing/ ; https://aws.amazon.com/api-gateway/pricing/ ; https://aws.amazon.com/dynamodb/pricing/ ; https://aws.amazon.com/cloudwatch/pricing/ ; https://aws.amazon.com/s3/pricing/ .
