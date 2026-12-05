from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def generate_dashboard(
    df: pd.DataFrame,
    daily_df: pd.DataFrame,
    category_df: pd.DataFrame,
    output_path: Path = Path("reports/productivity_dashboard.png"),
) -> Path:
    completed = df[df["status"] == "DONE"].copy()
    if completed.empty:
        raise ValueError("At least one DONE task is required to generate productivity charts.")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    sns.set_theme(style="whitegrid")
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("Task & Productivity Analytics Dashboard", fontsize=16, fontweight="bold")

    # 1. Daily Focus Time & 7-Day Rolling Trend
    if not daily_df.empty:
        axes[0, 0].bar(
            daily_df.index,
            daily_df["focus_minutes"],
            alpha=0.45,
            color="steelblue",
            label="Daily Focus Minutes",
        )
        axes[0, 0].plot(
            daily_df.index,
            daily_df["rolling_7d_minutes"],
            color="navy",
            linewidth=2.2,
            label="7-Day Rolling Average",
        )
        axes[0, 0].tick_params(axis="x", rotation=30)
        axes[0, 0].legend()
    axes[0, 0].set_title("Daily Focus Minutes & 7-Day Trend")
    axes[0, 0].set_xlabel("Date")
    axes[0, 0].set_ylabel("Minutes")

    # 2. Focus Time by Category
    if not category_df.empty:
        cat_sorted = category_df.sort_values("focus_minutes", ascending=True)
        axes[0, 1].barh(cat_sorted["category"], cat_sorted["focus_minutes"], color="teal")
    axes[0, 1].set_title("Focus Time by Category")
    axes[0, 1].set_xlabel("Completed Focus Minutes")
    axes[0, 1].set_ylabel("Category")

    # 3. Estimated vs. Actual Minutes
    valid_scatter = completed.dropna(subset=["est_minutes", "actual_minutes"])
    if not valid_scatter.empty:
        sns.scatterplot(
            data=valid_scatter,
            x="est_minutes",
            y="actual_minutes",
            hue="priority",
            palette="viridis",
            s=80,
            ax=axes[1, 0],
        )
        upper = max(float(valid_scatter["est_minutes"].max()), float(valid_scatter["actual_minutes"].max()), 30.0)
        axes[1, 0].plot([0, upper], [0, upper], linestyle="--", color="crimson", label="1:1 Ideal Estimate")
        axes[1, 0].legend()
    axes[1, 0].set_title("Estimated vs. Actual Minutes")
    axes[1, 0].set_xlabel("Estimated Minutes")
    axes[1, 0].set_ylabel("Actual Minutes")

    # 4. Completion Heatmap by Day & Hour
    heat_df = completed.dropna(subset=["completed_at"]).copy()
    if not heat_df.empty:
        heat_df["day"] = heat_df["completed_at"].dt.day_name()
        heat_df["hour"] = heat_df["completed_at"].dt.hour
        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        pivot = heat_df.pivot_table(
            index="day",
            columns="hour",
            values="id",
            aggfunc="count",
            fill_value=0,
        )
        pivot = pivot.reindex([d for d in day_order if d in pivot.index])
        sns.heatmap(pivot, cmap="YlGnBu", annot=True, fmt="g", cbar=True, ax=axes[1, 1])
    axes[1, 1].set_title("Completions by Day of Week & Hour")
    axes[1, 1].set_xlabel("Hour of Day (0-23)")
    axes[1, 1].set_ylabel("Day of Week")

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    plt.savefig(output, dpi=200)
    plt.close(fig)
    return output