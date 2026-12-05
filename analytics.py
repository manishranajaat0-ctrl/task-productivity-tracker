from typing import Any
import pandas as pd


class ProductivityAnalyzer:
    def __init__(self, tasks: list[dict[str, Any]]) -> None:
        self.tasks = tasks
        self.df = self._build_dataframe(tasks)

    def _build_dataframe(self, tasks: list[dict[str, Any]]) -> pd.DataFrame:
        columns = [
            "id",
            "title",
            "category",
            "priority",
            "status",
            "est_minutes",
            "actual_minutes",
            "created_at",
            "completed_at",
        ]
        if not tasks:
            return pd.DataFrame(columns=columns)

        df = pd.DataFrame(tasks)
        for col in columns:
            if col not in df.columns:
                df[col] = None

        df["priority"] = pd.to_numeric(df["priority"], errors="coerce").fillna(3).astype(int)
        df["est_minutes"] = pd.to_numeric(df["est_minutes"], errors="coerce").fillna(30).astype(float)
        df["actual_minutes"] = pd.to_numeric(df["actual_minutes"], errors="coerce")
        df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")
        df["completed_at"] = pd.to_datetime(df["completed_at"], errors="coerce")
        df["status"] = df["status"].fillna("TODO").astype(str).str.upper()
        df["category"] = df["category"].fillna("General").astype(str)
        return df

    def get_summary(self) -> dict[str, Any]:
        total_tasks = len(self.df)
        if total_tasks == 0:
            return {
                "total_tasks": 0,
                "completed_tasks": 0,
                "completion_rate_pct": 0.0,
                "total_focus_minutes": 0.0,
                "avg_actual_minutes": 0.0,
                "estimation_accuracy_pct": 0.0,
                "top_category": "N/A",
                "peak_hour": "N/A",
            }

        completed = self.df[self.df["status"] == "DONE"].copy()
        completed_valid_time = completed.dropna(subset=["actual_minutes"]).copy()
        completed_valid_time = completed_valid_time[completed_valid_time["actual_minutes"] > 0]

        total_focus = float(completed_valid_time["actual_minutes"].sum()) if not completed_valid_time.empty else 0.0
        avg_actual = float(completed_valid_time["actual_minutes"].mean()) if not completed_valid_time.empty else 0.0

        if not completed_valid_time.empty:
            ratios = completed_valid_time["est_minutes"] / completed_valid_time["actual_minutes"]
            est_accuracy = round(float(ratios.mean() * 100), 1)
            weighted = completed_valid_time.assign(
                score=completed_valid_time["priority"] * (completed_valid_time["actual_minutes"] / 60.0)
            )
            top_category = str(weighted.groupby("category")["score"].sum().idxmax())
        else:
            est_accuracy = 0.0
            top_category = str(self.df["category"].mode().iloc[0]) if not self.df["category"].empty else "N/A"

        completed_times = completed["completed_at"].dropna()
        peak_hour = f"{int(completed_times.dt.hour.mode().iloc[0]):02d}:00" if not completed_times.empty else "N/A"

        return {
            "total_tasks": int(total_tasks),
            "completed_tasks": int(len(completed)),
            "completion_rate_pct": round(float(len(completed) / total_tasks * 100), 1),
            "total_focus_minutes": round(total_focus, 1),
            "avg_actual_minutes": round(avg_actual, 1),
            "estimation_accuracy_pct": est_accuracy,
            "top_category": top_category,
            "peak_hour": peak_hour,
        }

    def get_daily_trends(self) -> pd.DataFrame:
        completed = self.df[self.df["status"] == "DONE"].copy()
        completed = completed.dropna(subset=["completed_at"])
        if completed.empty:
            return pd.DataFrame(columns=["tasks_done", "focus_minutes", "rolling_7d_minutes"])

        completed["date"] = completed["completed_at"].dt.normalize()
        completed["actual_minutes_filled"] = completed["actual_minutes"].fillna(completed["est_minutes"]).fillna(0.0)

        daily = (
            completed.groupby("date")
            .agg(
                tasks_done=("id", "count"),
                focus_minutes=("actual_minutes_filled", "sum"),
            )
            .sort_index()
        )
        full_index = pd.date_range(start=daily.index.min(), end=daily.index.max(), freq="D")
        daily = daily.reindex(full_index, fill_value=0)
        daily.index.name = "date"
        daily["rolling_7d_minutes"] = daily["focus_minutes"].rolling(window=7, min_periods=1).mean().round(1)
        return daily

    def get_category_breakdown(self) -> pd.DataFrame:
        if self.df.empty:
            return pd.DataFrame(columns=["category", "total_tasks", "completed_tasks", "focus_minutes"])

        work = self.df.copy()
        work["is_done"] = (work["status"] == "DONE").astype(int)
        work["done_minutes"] = work.apply(
            lambda r: r["actual_minutes"] if r["status"] == "DONE" and pd.notna(r["actual_minutes"]) else 0.0,
            axis=1,
        )
        grouped = (
            work.groupby("category", as_index=False)
            .agg(
                total_tasks=("id", "count"),
                completed_tasks=("is_done", "sum"),
                focus_minutes=("done_minutes", "sum"),
            )
            .sort_values(by="focus_minutes", ascending=False)
        )
        return grouped