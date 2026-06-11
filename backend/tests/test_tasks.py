from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.services.task_service import TaskService
from app.workers.runner import run_task
from tests.test_parsing import upload_markdown
from tests.test_sources import create_project


def test_create_parse_task_and_worker_success(client: TestClient) -> None:
    project_id = create_project(client)
    source_id = upload_markdown(client, project_id)

    created = client.post(f"/api/sources/{source_id}/parse-task")
    assert created.status_code == 202
    task = created.json()
    assert task["task_type"] == "parse_source"
    assert task["source_id"] == source_id
    assert task["status"] in {"pending", "running", "success"}

    fetched = client.get(f"/api/tasks/{task['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "success"
    assert fetched.json()["progress"] == 100
    assert fetched.json()["result"]["parsed_document_id"]

    listed = client.get(f"/api/projects/{project_id}/tasks")
    assert listed.status_code == 200
    assert listed.json()[0]["id"] == task["id"]

    source = client.get(f"/api/sources/{source_id}")
    assert source.status_code == 200
    assert source.json()["status"] == "parsed"


def test_worker_failure_saves_error_message(client: TestClient) -> None:
    project_id = create_project(client)
    source_id = upload_markdown(client, project_id)

    db = SessionLocal()
    try:
        task = TaskService(db).create_task(
            project_id=project_id,
            source_id=source_id,
            task_type="generate_wiki",
            payload={"source_id": source_id},
        )
        task_id = task.id
    finally:
        db.close()

    run_task(task_id)

    fetched = client.get(f"/api/tasks/{task_id}")
    assert fetched.status_code == 200
    data = fetched.json()
    assert data["status"] == "failed"
    assert data["error_message"] == "资料尚未解析"


def test_cancel_pending_task_and_project_running_count(client: TestClient) -> None:
    project_id = create_project(client)
    source_id = upload_markdown(client, project_id)

    db = SessionLocal()
    try:
        task = TaskService(db).create_task(
            project_id=project_id,
            source_id=source_id,
            task_type="parse_source",
            payload={"source_id": source_id},
        )
        task_id = task.id
    finally:
        db.close()

    project_before_cancel = client.get(f"/api/projects/{project_id}")
    assert project_before_cancel.status_code == 200
    assert project_before_cancel.json()["stats"]["running_tasks_count"] == 1

    cancelled = client.post(f"/api/tasks/{task_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    run_task(task_id)

    fetched = client.get(f"/api/tasks/{task_id}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "cancelled"

    project_after_cancel = client.get(f"/api/projects/{project_id}")
    assert project_after_cancel.status_code == 200
    assert project_after_cancel.json()["stats"]["running_tasks_count"] == 0
