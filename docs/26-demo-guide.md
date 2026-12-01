# Nova V1 — Reproducible portfolio demo

NovaRetail, its orders and policies are fictional. This Level 1 pilot recommends actions; employees retain decision authority. No real returns are authorized or executed.

## Quick start

Clone the repository and enter its directory. With Docker and Compose v2:

```bash
docker compose up -d --build
docker compose ps
curl -s http://localhost:8000/health
```

Open http://localhost:8000/ (in Codespaces, use the private forwarded port 8000). Wait for the container to be healthy. Rebuild after pulling changes: an old image can serve outdated code even when local tests pass. Do not run a second server on the same port.

Alternatively, stop the Docker service and use Python 3.10+:

```bash
docker compose stop
python -m pip install -r requirements-dev.txt -r requirements-api.txt
python -m pytest -q
python -m uvicorn nova.api:app --host 127.0.0.1 --port 8000
```

In Codespaces use host 0.0.0.0 with private port forwarding. If Docker is not installed, omit the Compose stop command. No OpenAI key is required for the default demo. CLI alternative: `python -m nova --demo --conversation portfolio-cli-01` (choose a fresh ID for a new conversation).

## Fictional dataset

Evaluation date: **2026-11-01**, fixed in demo mode; the basic CLI retains the real clock. Tests may inject another date.

| Order | Product | Purchase date | Elapsed days |
| --- | --- | --- | --- |
| 83921 | audífonos | 2026-10-18 | 14 |
| 65042 | televisor | 2026-10-10 | 22 |
| 75031 | audífonos | 2026-09-15 | 47 |

All three orders belong to electronics. The fictional return window is 30 days. The web footer identifies the simulated date; keep that static text synchronized with the demo clock.

## Seven repeatable scenarios

Send each quoted message separately. Refresh the web page before each independent scenario to create a fresh conversation ID.

| Scenario | Messages in order | Expected observation |
| --- | --- | --- |
| 1. Eligible | Quiero devolver unos audífonos → 83921 → audífonos → Está sellado | Elegible; 14 of 30 days |
| 2. Human review | Quiero devolver unos audífonos → 83921 → audífonos → Está dañado | Se requiere revisión; damage requires evaluation |
| 3. Corroboration mismatch | Quiero devolver unos audífonos → 83921 → televisor | Los datos no coinciden con el registro; no eligibility recommendation |
| 4. Policy interruption and resume | Quiero devolver unos audífonos → 83921 → audífonos → ¿Cuál es el plazo para realizar una devolución? → Continuar con la devolución | 30-day policy, source POL-RET-001#plazo, then resume at condition prompt |
| 5. Uncertainty | Repeat scenario 4 through resume, then No estoy seguro de la condición del producto. | Clarification, not an assumed condition or recommendation |
| 6. Expired order | Quiero devolver unos audífonos → 75031 → audífonos → Está sellado | No elegible; 47 days exceeds 30 despite acceptable condition/category |

### 7. Persistence across container restart

Use the API because browser refresh creates a new conversation ID. Choose a unique ID for each run, and reuse it for both requests.

```bash
CID="portfolio-persistence-$(date +%s)"
curl -s http://localhost:8000/chat -H "Content-Type: application/json" \
  -d "{\"conversation_id\":\"$CID\",\"message\":\"Quiero devolver unos audífonos\"}"
docker compose restart nova
docker compose ps
```

Wait until healthy, then in the same terminal:

```bash
curl -s http://localhost:8000/chat -H "Content-Type: application/json" \
  -d "{\"conversation_id\":\"$CID\",\"message\":\"83921\"}"
```

Expected transition: ASK_FOR_ORDER_ID → ASK_FOR_ORDER_DETAILS, ACTIVE throughout. The second response asks for the product to corroborate the provisional order ID.

Stop with `docker compose down` (preserves SQLite volume). Do not use `down -v` unless intentionally deleting persisted data.

## Evidence and boundaries

On December 1, 2026, the developer manually validated all seven scenarios in Codespaces using the rebuilt Docker image, including API continuation after restart. The earlier outdated image was diagnosed and rebuilt. The HTML served by the rebuilt container included the simulated date. Automated evidence: 245 tests passed in 1.38s on the Session 15 branch; after merging PR #18, the final main regression at commit 535b640 reported 245 passed, 1 warning in 1.29s. The warning is the known Starlette/HTTPX deprecation notice. These observations are not production performance or reliability metrics.

The default demo uses deterministic workflow, lexical policy retrieval with source IDs, rule-based condition interpretation and SQLite. The optional OpenAI condition adapter is CLI-only and opt-in. Semantic retrieval and evidence-verifier experiments are not wired into the chat. Corroboration is not authentication. No live orders, production authorization, public exposure, or multi-worker concurrency guarantees. Browser refresh does not restore chat history. The clarification prompt currently exposes the English enum UNKNOWN; a localized alternative is a usability improvement.

## Interview narrative (60–90 seconds)

Nova addresses a fictional retail team's need for consistent return guidance without giving an AI system authority to execute refunds. I separated language interpretation from deterministic business rules, modeled conversation state explicitly, and required order corroboration before eligibility evaluation. The demo shows eligible, ineligible and human-review outcomes, policy citation and resumption, uncertainty handling, and persistence across a container restart. I also evaluated semantic retrieval and LLM evidence verification separately; the verifier did not meet safety expectations and remains deferred. The next phase is a controlled cloud deployment with security, observability, CI/CD and cost controls. The business impact target is hypothetical, not measured customer impact.

See [architecture](05-architecture.md) and [roadmap](25-nova-v1-backlog.md).
