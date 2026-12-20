# To-Do API – From Code to Production

ESOF401 Software Deployment and Maintenance – Final Project

A small to-do REST API (Python / FastAPI) that is **packaged** with Docker, **built, tested and packaged automatically** with GitHub Actions, **monitored** with Prometheus + Grafana and **logged** with Grafana Loki.

| Phase | Tool |
|---|---|
| Packaging | Docker + Docker Compose |
| Deployment (CI/CD) | GitHub Actions (image pushed to GitHub Container Registry) |
| Monitoring | Prometheus + Grafana (dashboard + alert rules) |
| Logging (bonus) | Grafana Loki + Grafana Alloy |

## Architecture

```mermaid
flowchart LR
    dev[Developer] -- git push --> gh[GitHub repo]
    gh --> ci[GitHub Actions<br/>build → test → package → smoke test]
    ci -- docker image --> ghcr[GitHub Container Registry]

    subgraph compose[docker compose]
        api[To-Do API<br/>FastAPI :8000]
        prom[Prometheus :9090]
        graf[Grafana :3000]
        loki[Loki :3100]
        alloy[Alloy :12345]
    end

    user[User / traffic script] -- HTTP --> api
    prom -- scrapes /metrics every 5s --> api
    api -- JSON logs to stdout --> alloy
    alloy -- push logs --> loki
    graf -- PromQL --> prom
    graf -- LogQL --> loki
```

## API endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Health check (status, uptime, todo count) |
| GET | `/metrics` | Prometheus metrics |
| GET | `/todos` | List all todos |
| POST | `/todos` | Create a todo – body: `{"title": "...", "done": false}` |
| GET | `/todos/{id}` | Get one todo |
| DELETE | `/todos/{id}` | Delete a todo |
| GET | `/simulate/error` | Returns 500 and writes an error log (for the demo) |
| GET | `/simulate/slow?seconds=2` | Slow response (for the demo) |

Interactive API docs: http://localhost:8000/docs

## Project structure

```
app/                     application code
  main.py                endpoints + logging/metrics middleware
  logging_config.py      JSON log formatter
  metrics.py             Prometheus metrics
tests/                   pytest tests
scripts/generate_traffic.py   sends normal + error + slow requests
Dockerfile
docker-compose.yml       starts the API and all tools
.github/workflows/ci.yml CI/CD pipeline
monitoring/
  prometheus/            prometheus.yml + alert-rules.yml
  grafana/               datasources, dashboard provider, dashboard JSON
  loki/                  loki-config.yml
  alloy/                 config.alloy (log collector)
```

## How to run

**Requirements:** Docker Desktop (or Docker Engine + Compose v2), Python 3.10+ only for the traffic script. At least 8 GB RAM.

1. Clone the repository
   ```bash
   git clone <this-repo-url>
   cd <repo-folder>
   ```
2. Create your `.env` file (it is not committed)
   ```bash
   cp .env.example .env
   # then edit STUDENT_NAME, STUDENT_ID and GRAFANA_ADMIN_PASSWORD
   ```
3. Start everything
   ```bash
   docker compose up -d --build
   docker compose ps          # all containers should be "running"
   ```
4. Generate traffic (normal requests, 4xx, 5xx and slow requests)
   ```bash
   python scripts/generate_traffic.py --duration 120
   ```
5. Open the tools

   | Tool | URL | Login |
   |---|---|---|
   | API | http://localhost:8000/docs | – |
   | Grafana | http://localhost:3000 | `admin` / password from `.env` |
   | Prometheus | http://localhost:9090 | – |
   | Prometheus alerts | http://localhost:9090/alerts | – |
   | Alloy pipeline UI | http://localhost:12345 | – |

   The **To-Do API Dashboard** opens as Grafana's home page. It shows request rate, response time (p50/p95), error rate, status codes and the API logs. Use the **Level** drop-down at the top to filter logs by `info`, `warning` or `error`.

6. Stop
   ```bash
   docker compose down        # add -v to also delete stored data
   ```

### Searching logs in Grafana (Explore → Loki)

```logql
{service="todo-api"}                              # all logs
{service="todo-api", level="error"}               # only errors
{service="todo-api"} | json | status >= 400       # failed requests
{service="todo-api"} |= "Simulated failure"       # text search
```

### Run the tests without Docker

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -v
```

## CI/CD pipeline

`.github/workflows/ci.yml` runs on every push and pull request to `main`:

1. **Build** – installs dependencies and compiles the code
2. **Test** – runs the pytest tests
3. **Package** – builds the Docker image and pushes it to `ghcr.io/<owner>/<repo>` (only on `main`, not on pull requests)
4. **Smoke test** – starts the whole stack with `docker compose`, sends traffic and checks that metrics reach Prometheus and error logs reach Loki

No passwords or tokens are stored in the repository. The pipeline uses the built-in `GITHUB_TOKEN`, and local passwords are kept in `.env`.
