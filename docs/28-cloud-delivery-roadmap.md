# Nova Cloud — Delivery roadmap

Status: Session 16 discovery; no cloud resources provisioned.

| Session | Deliverable |
| --- | --- |
| 16 | Account assessment, architecture decision, cost assumptions and Definition of Done |
| 17 | Serverless readiness: Mangum adapter, DynamoDB repository, local regression tests |
| 18 | SAM infrastructure, IAM, protected access and first controlled deployment |
| 19 | GitHub Actions CI/CD, OIDC, versioned artifacts and manual deployment trigger |
| 20 | Operations: CloudWatch, rollback, security and FinOps |
| 21 | Cloud E2E validation, documentation and teardown |

## Definition of Done

- [ ] Application deployable from version-controlled code.
- [ ] Automated tests block defective versions.
- [ ] Infrastructure provisioned through AWS SAM.
- [ ] Conversation state persists in DynamoDB.
- [ ] Application access protected.
- [ ] Pipeline uses no permanent AWS credentials.
- [ ] Seven V1 functional scenarios validated in AWS (adapt restart scenario to independent Lambda invocations and durable state).
- [ ] Errors diagnosable through CloudWatch.
- [ ] Rollback to a previous version demonstrated.
- [ ] Infrastructure reproducibly removable.
- [ ] Spend and residual billable resources checked, including delayed billing.
- [ ] Architecture and operating procedure documented.

## Delivery controls

CI: pytest, dependency/security checks, SAM validation and successful build. Proposed gates: all tests pass, no detected critical vulnerabilities, valid infrastructure and successful artifact build. CD: explicit manual deployment trigger, smoke tests and documented rollback on failure. Exact tooling and thresholds to be finalized during implementation. No automatic production deployment.

## Scope

Near-zero cost, on-demand usage, fictional data only. Production-like practices rather than production readiness. Evidence verifier remains the final deferred item and is not part of this phase.

See [ADR-001](27-adr-001-serverless-deployment.md).
