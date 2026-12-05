from pathlib import Path
import pytest

from analytics import ProductivityAnalyzer
from storage import StorageError, TaskStorage, ValidationError
from visualizer import generate_dashboard


def test_crud_and_search(tmp_path: Path) -> None:
    store = TaskStorage(tmp_path / "tasks.json")
    t1 = store.add_task("Build parser", "Backend", 4, 60)
    t2 = store.add_task("Write docs", "Docs", 2, 30)

    assert t1["id"] == 1
    assert len(store.list_tasks()) == 2
    assert len(store.search_tasks(keyword="parser")) == 1
    assert len(store.search_tasks(category="Docs")) == 1

    updated = store.update_task(t1["id"], status="DONE", actual_minutes=50)
    assert updated["status"] == "DONE"
    assert updated["actual_minutes"] == 50
    assert updated["completed_at"] is not None

    deleted = store.delete_task(t2["id"])
    assert deleted["id"] == t2["id"]
    assert len(store.list_tasks()) == 1


@pytest.mark.parametrize(
    "title,priority,est_minutes",
    [
        ("", 3, 30),
        ("   ", 3, 30),
        ("Task", 0, 30),
        ("Task", 6, 30),
        ("Task", 3, 0),
        ("Task", 3, -15),
    ],
)
def test_invalid_inputs(tmp_path: Path, title: str, priority: int, est_minutes: int) -> None:
    store = TaskStorage(tmp_path / "tasks.json")
    with pytest.raises(ValidationError):
        store.add_task(title, "General", priority, est_minutes)


def test_missing_id_and_corrupt_json(tmp_path: Path) -> None:
    db_file = tmp_path / "tasks.json"
    store = TaskStorage(db_file)
    with pytest.raises(KeyError):
        store.update_task(999, title="Missing")
    with pytest.raises(KeyError):
        store.delete_task(999)

    db_file.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(StorageError):
        store.list_tasks()


def test_analytics_and_chart_generation(tmp_path: Path) -> None:
    store = TaskStorage(tmp_path / "tasks.json")
    t1 = store.add_task("Task A", "Work", 5, 60)
    store.add_task("Task B", "Study", 3, 40)
    store.update_task(t1["id"], status="DONE", actual_minutes=60)

    analyzer = ProductivityAnalyzer(store.list_tasks())
    summary = analyzer.get_summary()
    assert summary["total_tasks"] == 2
    assert summary["completed_tasks"] == 1
    assert summary["completion_rate_pct"] == 50.0

    chart_path = generate_dashboard(
        analyzer.df,
        analyzer.get_daily_trends(),
        analyzer.get_category_breakdown(),
        tmp_path / "chart.png",
    )
    assert chart_path.exists()