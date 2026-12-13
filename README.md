# Aether Pay

Payment backend built with the single PyPI package **[`aether-framework[server]`](https://pypi.org/project/aether-framework/)**.

## Features used
- **Core & DI (`aether`)**: `@Module`, `@Injectable`, `OnModuleInit`, constructor injection
- **HTTP & OpenAPI (`aether_http`)**: `@Controller`, `@Get`, `@Post`, `@HttpCode`, `Body`, `Param`, `Header`, `RateLimitGuard`, `RequestIdMiddleware`, `SecurityHeadersMiddleware`, `CORSMiddleware`, `/docs`, `/redoc`, `/openapi.json`
- **Database (`aether_database`)**: `DatabaseModule.for_root(...)` with `SqliteDatabase` (accounts, payments, double-entry ledger)
- **Cache (`aether_redis`)**: `RedisModule.for_root(...)` with `InMemoryCacheStore` (account TTL cache + idempotency key replay)
- **Events (`aether_events`)**: `EventsModule`, `EventBus.publish(...)`, `@OnEvent` audit listener
- **Jobs (`aether_jobs`)**: `ScheduleModule`, `@Interval(30.0)` reconciliation job
- **Config (`aether_config`)**: `aether.config.json` + `aether.lock` verification
- **Testing (`aether_testing`)**: `TestApplication` + `TestHttpClient`

## Setup & Run

```bash
python3.12 -m venv .venv
.venv/bin/pip install "aether-framework[server]"

# Run the server
.venv/bin/uvicorn app.main:app --reload
```

Open Swagger UI at http://127.0.0.1:8000/docs

## Run Tests

```bash
.venv/bin/python -m unittest discover -s tests -t .
```
