import json
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .database import connection, init_db
from .schemas import Review, Task, TaskMove
DATA = Path(__file__).resolve().parents[1] / 'data'
@asynccontextmanager
async def lifespan(app):
    init_db()
    with connection() as db:
        for item in json.loads((DATA / 'sample_tasks.json').read_text()):
            task = Task.model_validate(item)
            db.execute('INSERT OR IGNORE INTO demo_tasks VALUES (?,?)', (task.id, task.model_dump_json()))
    yield
app = FastAPI(title='ReviewPulse starter — local demo only', lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=['http://localhost:3000','http://127.0.0.1:3000'], allow_methods=['GET','PATCH'], allow_headers=['*'])
@app.get('/health')
def health(): return {'status':'ok','mode':'demo'}
@app.get('/api/projects/1/reviews', response_model=list[Review])
def reviews(): return json.loads((DATA / 'sample_reviews.json').read_text())
@app.get('/api/projects/1/tasks', response_model=list[Task])
def tasks():
    with connection() as db:
        return [Task.model_validate_json(r['payload']) for r in db.execute('SELECT payload FROM demo_tasks ORDER BY id')]
@app.patch('/api/projects/1/tasks/{task_id}/status', response_model=Task)
def move(task_id: int, body: TaskMove):
    with connection() as db:
        row = db.execute('SELECT payload FROM demo_tasks WHERE id=?',(task_id,)).fetchone()
        if not row: raise HTTPException(404,'Task not found')
        task = Task.model_validate_json(row['payload'])
        task.status = body.status
        db.execute('UPDATE demo_tasks SET payload=? WHERE id=?',(task.model_dump_json(),task_id))
        return task
