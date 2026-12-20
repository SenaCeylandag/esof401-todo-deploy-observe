from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="To-Do API")


class TodoIn(BaseModel):
    title: str
    done: bool = False


class Todo(TodoIn):
    id: int


# simple in-memory storage (enough for this project)
todos: dict[int, Todo] = {}
next_id = 1


@app.get("/todos")
def list_todos():
    return list(todos.values())


@app.post("/todos", status_code=201)
def create_todo(item: TodoIn):
    global next_id
    todo = Todo(id=next_id, **item.model_dump())
    todos[next_id] = todo
    next_id += 1
    return todo


@app.get("/todos/{todo_id}")
def get_todo(todo_id: int):
    if todo_id not in todos:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todos[todo_id]


@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int):
    if todo_id not in todos:
        raise HTTPException(status_code=404, detail="Todo not found")
    del todos[todo_id]
