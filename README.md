# Product Catalog API

A portfolio-ready backend implementation of an e-commerce product catalog, built with **Python, FastAPI, PostgreSQL, SQLAlchemy, and optional Redis caching**.

## Features

- Product CRUD: create, retrieve, replace, partially update, and delete
- Filter by category and minimum/maximum price
- Cursor-based pagination with a stable `(created_at, id)` ordering
- Input validation and consistent HTTP status codes
- PostgreSQL indexes for common catalog access patterns
- Optional Redis cache for product detail reads, with invalidation on update/delete
- OpenAPI/Swagger documentation
- Docker Compose development environment

## Run with Docker

```bash
docker compose up --build
```

API: http://localhost:8000  
Swagger UI: http://localhost:8000/docs  
Health: http://localhost:8000/health

The first startup creates the table automatically for this take-home project. For production, replace `create_all` with Alembic migrations.

## Run locally

Requires Python 3.11+ and PostgreSQL.

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
uvicorn app.main:app --reload
```

Set `DATABASE_URL` and optionally `REDIS_URL` in `.env`. If Redis is unavailable, the API continues without the cache.

## API

Base path: `/api/v1`

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/products` | Create product |
| GET | `/products/{id}` | Get product |
| PUT | `/products/{id}` | Replace all editable fields |
| PATCH | `/products/{id}` | Update supplied fields only |
| DELETE | `/products/{id}` | Delete product |
| GET | `/products` | List/filter/page products |

### Create product

```bash
curl -X POST http://localhost:8000/api/v1/products \
  -H "Content-Type: application/json" \
  -d '{"name":"Pegasus Runner","description":"Road running shoe","category":"shoes","price":"129.99"}'
```

### Filter and paginate

```bash
curl "http://localhost:8000/api/v1/products?category=shoes&min_price=50&max_price=200&limit=20"
```

Use the returned `next_cursor` as the `cursor` query parameter to fetch the next page.

### Partial update

```bash
curl -X PATCH http://localhost:8000/api/v1/products/PRODUCT_UUID \
  -H "Content-Type: application/json" \
  -d '{"price":"119.99"}'
```

## Design decisions

- **PostgreSQL:** structured product data, transactions, constraints, and flexible filtering suit this read-heavy catalog.
- **Indexes:** category, price (composite with category), and pagination ordering support common queries. Indexes should be validated against real query plans.
- **Cursor pagination:** avoids increasingly expensive large offsets and gives stable traversal when ordered by creation time and ID.
- **Redis:** caches hot product detail reads. Updates and deletes invalidate the corresponding key. List-query caching is intentionally not included yet because filter combinations and invalidation are more complex.
- **Stateless API:** allows multiple application instances behind a load balancer.
