import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from app.logging_config import setup_logging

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


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception(
            "Unhandled error",
            extra={"extra": {"method": request.method, "path": request.url.path}},
        )
        raise
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    logger.info(
        "Request handled",
        extra={
            "extra": {
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": duration_ms,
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
    logger.info("Todo deleted", extra={"extra": {"todo_id": todo_id}})
