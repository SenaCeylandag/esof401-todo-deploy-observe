import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel

from app.logging_config import setup_logging
from app.metrics import REQUEST_COUNT, REQUEST_LATENCY, TODO_COUNT

logger = setup_logging()
START_TIME = time.time()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("To-Do API started")
    yield
    logger.info("To-Do API stopped")


app = FastAPI(title="To-Do API", lifespan=lifespan)


class TodoIn(BaseModel):
    title: str
    done: bool = False


class Todo(TodoIn):
    id: int


# simple in-memory storage (enough for this project)
todos: dict[int, Todo] = {}
next_id = 1


def endpoint_name(request: Request) -> str:
    # use the route template (/todos/{todo_id}) instead of the real path (/todos/5)
    # so Prometheus does not get a new time series for every id
    route = request.scope.get("route")
    return route.path if route else "unknown"


@app.middleware("http")
async def log_and_measure(request: Request, call_next):
    start = time.perf_counter()
    try:
        response = await call_next(request)
        status = response.status_code
    except Exception:
        status = 500
        logger.exception(
            "Unhandled error",
            extra={"extra": {"method": request.method, "path": request.url.path}},
        )
        response = Response("Internal Server Error", status_code=500)

    duration = time.perf_counter() - start
    endpoint = endpoint_name(request)

    # don't count Prometheus scraping itself
    if endpoint != "/metrics":
        REQUEST_COUNT.labels(request.method, endpoint, str(status)).inc()
        REQUEST_LATENCY.labels(request.method, endpoint).observe(duration)
        logger.info(
            "Request handled",
            extra={
                "extra": {
                    "method": request.method,
                    "path": request.url.path,
                    "status": status,
                    "duration_ms": round(duration * 1000, 2),
                }
            },
        )
    return response


@app.get("/health")
def health():
    return {
        "status": "ok",
        "uptime_seconds": round(time.time() - START_TIME, 1),
        "todo_count": len(todos),
    }


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/todos")
def list_todos():
    return list(todos.values())


@app.post("/todos", status_code=201)
def create_todo(item: TodoIn):
    global next_id
    if not item.title.strip():
        logger.warning("Rejected todo with empty title")
        raise HTTPException(status_code=400, detail="Title cannot be empty")
    todo = Todo(id=next_id, **item.model_dump())
    todos[next_id] = todo
    next_id += 1
    TODO_COUNT.set(len(todos))
    logger.info("Todo created", extra={"extra": {"todo_id": todo.id}})
    return todo


@app.get("/todos/{todo_id}")
def get_todo(todo_id: int):
    if todo_id not in todos:
        logger.warning("Todo not found", extra={"extra": {"todo_id": todo_id}})
        raise HTTPException(status_code=404, detail="Todo not found")
    return todos[todo_id]


@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int):
    if todo_id not in todos:
        logger.warning("Todo not found", extra={"extra": {"todo_id": todo_id}})
        raise HTTPException(status_code=404, detail="Todo not found")
    del todos[todo_id]
    TODO_COUNT.set(len(todos))
    logger.info("Todo deleted", extra={"extra": {"todo_id": todo_id}})


# --- endpoints used only to demonstrate errors and slow requests ---

@app.get("/simulate/error")
def simulate_error():
    logger.error("Simulated failure: database connection lost")
    raise HTTPException(status_code=500, detail="Simulated server error")


@app.get("/simulate/slow")
def simulate_slow(seconds: float = 1.5):
    seconds = min(max(seconds, 0), 5)  # max 5 seconds
    logger.warning("Slow request simulated", extra={"extra": {"seconds": seconds}})
    time.sleep(seconds)
    return {"slept_seconds": seconds}
