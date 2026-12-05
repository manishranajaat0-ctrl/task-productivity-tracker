import json
from datetime import datetime
from pathlib import Path
from typing import Any

DEFAULT_DATA_FILE = Path("data/tasks.json")
VALID_PRIORITIES = {1, 2, 3, 4, 5}
VALID_STATUSES = {"TODO", "IN_PROGRESS", "DONE"}


class StorageError(Exception):
    """Raised when task file operations fail."""


class ValidationError(Exception):
    """Raised when task input values are invalid."""


class TaskStorage:
    def __init__(self, file_path: Path = DEFAULT_DATA_FILE) -> None:
        self.file_path = Path(file_path)
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.file_path.exists():
            self._write_tasks([])

    def _read_tasks(self) -> list[dict[str, Any]]:
        try:
            raw = self.file_path.read_text(encoding="utf-8").strip()
            if not raw:
                return []
            data = json.loads(raw)
            if not isinstance(data, list):
                raise StorageError("Task storage file must contain a JSON list.")
            return data
        except json.JSONDecodeError as exc:
            raise StorageError(f"Corrupted JSON file: {exc}") from exc
        except OSError as exc:
            raise StorageError(f"Unable to read task file: {exc}") from exc

    def _write_tasks(self, tasks: list[dict[str, Any]]) -> None:
        try:
            self.file_path.write_text(
                json.dumps(tasks, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError as exc:
            raise StorageError(f"Unable to write task file: {exc}") from exc

    def _validate_priority(self, priority: int) -> int:
        if isinstance(priority, bool) or not isinstance(priority, int) or priority not in VALID_PRIORITIES:
            raise ValidationError("Priority must be an integer between 1 and 5.")
        return priority

    def _validate_status(self, status: str) -> str:
        normalized = str(status).strip().upper()
        if normalized not in VALID_STATUSES:
            raise ValidationError("Status must be TODO, IN_PROGRESS, or DONE.")
        return normalized

    def _validate_minutes(self, value: int, field_name: str, allow_none: bool = False) -> int | None:
        if value is None and allow_none:
            return None
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0 or value > 1440:
            raise ValidationError(f"{field_name} must be an integer between 1 and 1440.")
        return value

    def _validate_title(self, title: str) -> str:
        cleaned = str(title).strip()
        if not cleaned:
            raise ValidationError("Task title cannot be empty.")
        return cleaned

    def _validate_category(self, category: str) -> str:
        cleaned = str(category).strip() or "General"
        return cleaned

    def add_task(
        self,
        title: str,
        category: str = "General",
        priority: int = 3,
        est_minutes: int = 30,
    ) -> dict[str, Any]:
        clean_title = self._validate_title(title)
        clean_category = self._validate_category(category)
        valid_priority = self._validate_priority(priority)
        valid_est = self._validate_minutes(est_minutes, "Estimated minutes")

        tasks = self._read_tasks()
        next_id = max((int(t.get("id", 0)) for t in tasks), default=0) + 1
        now_iso = datetime.now().isoformat(timespec="seconds")

        task = {
            "id": next_id,
            "title": clean_title,
            "category": clean_category,
            "priority": valid_priority,
            "status": "TODO",
            "est_minutes": valid_est,
            "actual_minutes": None,
            "created_at": now_iso,
            "completed_at": None,
        }
        tasks.append(task)
        self._write_tasks(tasks)
        return task

    def list_tasks(self) -> list[dict[str, Any]]:
        return self._read_tasks()

    def get_task(self, task_id: int) -> dict[str, Any]:
        if isinstance(task_id, bool) or not isinstance(task_id, int) or task_id <= 0:
            raise ValidationError("Task ID must be a positive integer.")
        for task in self._read_tasks():
            if int(task.get("id", -1)) == task_id:
                return task
        raise KeyError(f"Task with ID {task_id} not found.")

    def search_tasks(self, keyword: str = "", category: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
        tasks = self._read_tasks()
        kw = keyword.strip().lower()
        cat = category.strip().lower() if category else None
        st = self._validate_status(status) if status else None

        results = []
        for task in tasks:
            title_match = kw in str(task.get("title", "")).lower() if kw else True
            cat_match = str(task.get("category", "")).lower() == cat if cat else True
            status_match = str(task.get("status", "")).upper() == st if st else True
            if title_match and cat_match and status_match:
                results.append(task)
        return results

    def update_task(
        self,
        task_id: int,
        title: str | None = None,
        category: str | None = None,
        priority: int | None = None,
        status: str | None = None,
        est_minutes: int | None = None,
        actual_minutes: int | None = None,
    ) -> dict[str, Any]:
        if isinstance(task_id, bool) or not isinstance(task_id, int) or task_id <= 0:
            raise ValidationError("Task ID must be a positive integer.")

        tasks = self._read_tasks()
        for task in tasks:
            if int(task.get("id", -1)) == task_id:
                if title is not None:
                    task["title"] = self._validate_title(title)
                if category is not None:
                    task["category"] = self._validate_category(category)
                if priority is not None:
                    task["priority"] = self._validate_priority(priority)
                if est_minutes is not None:
                    task["est_minutes"] = self._validate_minutes(est_minutes, "Estimated minutes")
                if actual_minutes is not None:
                    task["actual_minutes"] = self._validate_minutes(actual_minutes, "Actual minutes")
                if status is not None:
                    new_status = self._validate_status(status)
                    task["status"] = new_status
                    if new_status == "DONE":
                        if task.get("actual_minutes") is None:
                            task["actual_minutes"] = task.get("est_minutes", 30)
                        if task.get("completed_at") is None:
                            task["completed_at"] = datetime.now().isoformat(timespec="seconds")
                    else:
                        task["completed_at"] = None

                self._write_tasks(tasks)
                return task

        raise KeyError(f"Task with ID {task_id} not found.")

    def delete_task(self, task_id: int) -> dict[str, Any]:
        if isinstance(task_id, bool) or not isinstance(task_id, int) or task_id <= 0:
            raise ValidationError("Task ID must be a positive integer.")

        tasks = self._read_tasks()
        for index, task in enumerate(tasks):
            if int(task.get("id", -1)) == task_id:
                removed = tasks.pop(index)
                self._write_tasks(tasks)
                return removed

        raise KeyError(f"Task with ID {task_id} not found.")