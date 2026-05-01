# Order Processing System (FastAPI)

A lightweight, production-oriented order processing backend built with FastAPI and SQLAlchemy using clean architecture style separation.

## Features

- FastAPI API endpoints with automatic Swagger docs (`/docs`)
- SQLAlchemy ORM with SQLite default and PostgreSQL support
- Order lifecycle rules with strict status transitions
- Non-destructive cancellation (`POST /orders/{id}/cancel`)
- Background scheduler (every 5 minutes) to promote stale pending orders
- Basic structured logging and HTTP error handling
- Automatic table creation on app startup

## Project Structure

```text
order-processing-system/
  app/
    core/
      logging_config.py
      scheduler.py
    models/
      order.py
      order_item.py
    routes/
      orders.py
    schemas/
      order.py
    services/
      order_service.py
    database.py
    main.py
  requirements.txt
  README.md
```

## Run Locally

1. Create and activate a virtual environment:

   - Windows PowerShell:
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```

2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. (Optional) Set a PostgreSQL connection string:

   ```powershell
   $env:DATABASE_URL="postgresql+psycopg2://user:password@localhost:5432/orders_db"
   ```

   If not set, SQLite is used by default (`sqlite:///./orders.db`).

4. Start the app:

   ```powershell
   uvicorn app.main:app --reload
   ```

5. Open API docs:

   - Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
   - ReDoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

## API Examples

### 1) Create Order

`POST /orders`

```json
{
  "customer_email": "customer@example.com",
  "items": [
    { "product_name": "Laptop Stand", "quantity": 1, "price": 49.99 },
    { "product_name": "USB-C Cable", "quantity": 2, "price": 9.5 }
  ]
}
```

Notes:
- `total_amount` is not accepted from the client.
- Server computes: `sum(quantity * price)`.

### 2) Get Order

`GET /orders/1`

### 3) List Orders (Optional Status Filter)

`GET /orders`

`GET /orders?status=PENDING`

### 4) Update Status

`PUT /orders/1/status`

```json
{ "status": "SHIPPED" }
```

Allowed transitions:
- `PENDING -> PROCESSING -> SHIPPED -> DELIVERED`
- `PENDING -> CANCELLED`

Rules:
- No cancellation after `PROCESSING`.
- No changes allowed after `DELIVERED` or `CANCELLED`.
- Idempotent-safe: requesting same status returns current order without error.

### 5) Cancel Order (Non-Destructive)

`POST /orders/1/cancel`

This updates status to `CANCELLED` (does not delete row).

## Design Decisions

- **Clean separation**: `routes` (HTTP), `services` (business rules), `models` (ORM), `schemas` (validation), `core` (cross-cutting concerns).
- **Server-owned totals**: prevents client tampering with `total_amount`.
- **Enum status machine**: keeps lifecycle rules explicit and easy to audit.
- **Age-based scheduler**: only promotes pending orders older than 5 minutes to avoid immediate transitions for fresh orders.
- **SQLite default**: low setup overhead for local development; PostgreSQL supported through environment config.

## AI Usage Explanation

This project was created with AI-assisted scaffolding and implementation:
- AI generated initial module structure, API contracts, model/schema/service wiring, and README baseline.
- Business constraints were explicitly encoded from user requirements: status transitions, non-destructive cancellation, idempotent status updates, and stale-order scheduler behavior.
- Human review is still required for production deployment readiness, especially around testing depth, security hardening, and observability details.
- Suggested verification after generation:
  - create/list/get/update/cancel endpoint checks
  - transition edge-case checks (invalid transitions, terminal states)
  - scheduler timing behavior validation
  - database engine compatibility checks (SQLite/PostgreSQL)
- During review, I refined AI-generated suggestions by changing cancellation from DELETE to POST /orders/{id}/cancel, adding CANCELLED status, ensuring total_amount is calculated server-side, and improving scheduler logic to update only stale PENDING orders.

## Known Trade-offs / Future Improvements

- Add automated tests (unit + integration) for service logic and API routes.
- Introduce database migrations (Alembic) instead of startup-only table creation.
- Use `Decimal` for monetary values instead of floating-point.
- Add pagination and query limits for large order datasets.
- Add authn/authz and request tracing for production deployments.
