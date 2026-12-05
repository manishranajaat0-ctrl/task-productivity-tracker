import json
import random
from datetime import datetime, timedelta
from pathlib import Path

DEFAULT_OUTPUT = Path("data/tasks.json")

SAMPLE_TEMPLATES = [
    ("Implement task CRUD module", "Development", 4, 60, 70),
    ("Write unit and boundary tests", "Testing", 4, 45, 40),
    ("Clean dataset with Pandas", "Analytics", 3, 50, 55),
    ("Design dashboard charts", "Visualization", 3, 60, 65),
    ("Fix input validation edge cases", "Development", 5, 40, 50),
    ("Prepare project report", "Documentation", 2, 45, 35),
    ("Refactor helper functions", "Development", 3, 30, 30),
    ("Verify sample output traces", "Testing", 2, 25, 20),
]


def seed_sample_tasks(output_path: Path = DEFAULT_OUTPUT, days: int = 10, per_day: int = 2) -> list[dict]:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    tasks: list[dict] = []
    task_id = 1

    for day_offset in range(days):
        base_day = now - timedelta(days=day_offset)
        for _ in range(per_day):
            title, category, priority, est_min, base_actual = random.choice(SAMPLE_TEMPLATES)
            actual_min = max(10, int(base_actual * random.uniform(0.8, 1.25)))
            hour = random.choice([9, 10, 11, 14, 16, 19, 21])
            completed_dt = base_day.replace(hour=hour, minute=random.randint(0, 55), second=0, microsecond=0)
            created_dt = completed_dt - timedelta(hours=random.randint(1, 6))

            tasks.append(
                {
                    "id": task_id,
                    "title": f"{title} #{task_id}",
                    "category": category,
                    "priority": priority,
                    "status": "DONE",
                    "est_minutes": est_min,
                    "actual_minutes": actual_min,
                    "created_at": created_dt.isoformat(timespec="seconds"),
                    "completed_at": completed_dt.isoformat(timespec="seconds"),
                }
            )
            task_id += 1

    for idx in range(2):
        title, category, priority, est_min, _ = SAMPLE_TEMPLATES[idx]
        tasks.append(
            {
                "id": task_id,
                "title": f"Pending: {title}",
                "category": category,
                "priority": priority,
                "status": "TODO",
                "est_minutes": est_min,
                "actual_minutes": None,
                "created_at": now.isoformat(timespec="seconds"),
                "completed_at": None,
            }
        )
        task_id += 1

    path.write_text(json.dumps(tasks, indent=2, ensure_ascii=False), encoding="utf-8")
    return tasks


if __name__ == "__main__":
    seed_sample_tasks()
    print(f"Sample data written to {DEFAULT_OUTPUT}")