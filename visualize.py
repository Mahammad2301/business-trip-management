import matplotlib.pyplot as plt

from models import (
    CATEGORIES, STATUSES,
    budget_report, expenses_by_category, trips_by_status,
)

BLUE = "#257de0"
ORANGE = "#f47230"
TEXT = "#191919"
MUTED = "#666666"


def _style(ax):
    """Sakit görünüş: yalnız alt və sol xətt, yüngül şəbəkə."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color("#cccccc")
    ax.spines["bottom"].set_color("#cccccc")
    ax.tick_params(colors=MUTED)
    ax.set_axisbelow(True)


def budget_vs_spent():
    """Hər ezamiyyət üçün büdcə ilə faktiki xərcin müqayisəsi."""
    rows = budget_report()
    if not rows:
        print("Qrafik üçün məlumat yoxdur.")
        return

    labels = [f"#{r[0]} {r[1]}" for r in rows]
    budgets = [float(r[2]) for r in rows]
    spent = [float(r[3]) for r in rows]
    x = range(len(rows))
    width = 0.38

    fig, ax = plt.subplots(figsize=(9, 5))
    b1 = ax.bar([i - width / 2 for i in x], budgets, width, label="Büdcə", color=BLUE)
    b2 = ax.bar([i + width / 2 for i in x], spent, width, label="Faktiki xərc", color=ORANGE)
    ax.bar_label(b1, fmt="%.0f", padding=2, color=TEXT, fontsize=9)
    ax.bar_label(b2, fmt="%.0f", padding=2, color=TEXT, fontsize=9)

    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel("AZN", color=MUTED)
    ax.set_title("Ezamiyyətlər üzrə büdcə və faktiki xərc", color=TEXT)
    ax.yaxis.grid(True, color="#e6e6e6")
    ax.legend(frameon=False)
    _style(ax)
    fig.tight_layout()
    plt.show()


def expenses_by_category_chart():
    """Xərclərin kateqoriyalar üzrə paylanması."""
    rows = expenses_by_category()
    if not rows:
        print("Qrafik üçün məlumat yoxdur.")
        return

    # ən böyüyü yuxarıda görünsün deyə siyahını çeviririk
    rows = list(reversed(rows))
    names = [CATEGORIES.get(r[0], r[0]) for r in rows]
    totals = [float(r[1]) for r in rows]

    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.barh(names, totals, color=BLUE, height=0.55)
    ax.bar_label(bars, fmt="%.2f", padding=3, color=TEXT, fontsize=9)

    ax.set_xlabel("AZN", color=MUTED)
    ax.set_title("Xərclərin kateqoriyalar üzrə paylanması", color=TEXT)
    ax.xaxis.grid(True, color="#e6e6e6")
    ax.margins(x=0.12)
    _style(ax)
    fig.tight_layout()
    plt.show()


def trips_by_status_chart():
    """Ezamiyyətlərin statuslar üzrə sayı."""
    rows = trips_by_status()
    if not rows:
        print("Qrafik üçün məlumat yoxdur.")
        return

    names = [STATUSES.get(r[0], r[0]) for r in rows]
    counts = [int(r[1]) for r in rows]

    fig, ax = plt.subplots(figsize=(7, 4.5))
    bars = ax.bar(names, counts, color=BLUE, width=0.5)
    ax.bar_label(bars, padding=3, color=TEXT, fontsize=10)

    ax.set_ylabel("Ezamiyyət sayı", color=MUTED)
    ax.set_title("Ezamiyyətlərin statuslar üzrə sayı", color=TEXT)
    ax.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.yaxis.grid(True, color="#e6e6e6")
    ax.margins(y=0.15)
    _style(ax)
    fig.tight_layout()
    plt.show()


def show_all():
    budget_vs_spent()
    expenses_by_category_chart()
    trips_by_status_chart()


if __name__ == "__main__":
    show_all()
