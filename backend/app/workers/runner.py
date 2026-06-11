from app.db.session import SessionLocal
from app.core.errors import AppError
from app.services.task_service import TASK_STATUS_CANCELLED, TaskService
from app.workers.registry import TaskCancelled, TaskContext, registry


def run_task(task_id: str) -> None:
    db = SessionLocal()
    service = TaskService(db)
    try:
        task = service.get_task(task_id)
        if task.status == TASK_STATUS_CANCELLED:
            return

        task = service.mark_running(task_id, "执行中")
        if task.status == TASK_STATUS_CANCELLED:
            return
        handler = registry.get(task.task_type)
        result = handler(TaskContext(db, task), task.payload or {})
        service.mark_success(task_id, result=result, message="完成")
    except TaskCancelled:
        service.cancel_task(task_id)
    except AppError as exc:
        service.mark_failed(task_id, error_message=exc.message, message="失败")
    except Exception as exc:
        service.mark_failed(task_id, error_message=str(exc), message="失败")
    finally:
        db.close()
