# Task and Productivity Management System

A single Python application for task management, JSON persistence, Pandas productivity analytics, visual dashboard generation, and input validation.

## Project Files

- `main.py`: Single interactive menu entry point for all features.
- `storage.py`: JSON storage (`data/tasks.json`), input validation, and add, display, search, update, and delete operations.
- `analytics.py`: Pandas metrics, completion rate, estimation accuracy, daily trends, and category summaries.
- `visualizer.py`: Matplotlib and Seaborn multi-panel productivity chart generator.
- `seed_data.py`: Generates sample task records for testing and demonstration.
- `tests/test_app.py`: Automated tests covering valid, invalid, and error cases.

## Execution Steps

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
