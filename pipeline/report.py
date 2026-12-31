"""Step 5 - Report: save the tables and draw the charts."""
import matplotlib

matplotlib.use("Agg")  # draw to files, without opening windows
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from pipeline.settings import IMAGES, RESULTS

BLUE, ORANGE, LIGHT_BLUE = "#257de0", "#f47230", "#b6d5f8"
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
PRICE_LIMITS = [0, 100, 150, 200, 300, 500, 1000]
PRICE_BANDS = ["up to 100", "100-150", "150-200", "200-300", "300-500", "500-1,000"]
LABELS = {
    "km_trevi": "Distance from the Trevi Fountain", "guests": "Number of guests", "bedrooms": "Bedrooms",
    "bathrooms": "Bathrooms", "reviews": "Number of reviews", "rating": "Review score",
    "km_vatican": "Distance from the Vatican", "room_type": "Room type", "km_colosseum": "Distance from the Colosseum",
    "nights": "Nights in the quote", "amenities": "Number of amenities", "weekend": "Weekend arrival",
}

plt.rcParams.update({
    "font.size": 11, "text.color": INK, "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED, "xtick.color": INK, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "savefig.dpi": 200, "savefig.facecolor": "white",
})


def errors_by(groups, real, estimate):
    """Typical error for each group. A negative difference means that the estimate is too low."""
    data = pd.DataFrame({"real": real, "difference": 100 * (estimate - real) / real})
    data["error"] = data["difference"].abs()
    table = data.groupby(groups, observed=True).agg(
        listings=("real", "size"), median_price_eur=("real", "median"),
        median_error_pct=("error", "median"), median_difference_pct=("difference", "median"))
    return table.round(1).reset_index()


def price_bands(prices):
    return pd.cut(prices, PRICE_LIMITS, labels=PRICE_BANDS).rename("real_price_eur")


def save_table(table, name):
    RESULTS.mkdir(exist_ok=True)
    table.to_csv(RESULTS / name, index=False, encoding="utf-8", lineterminator="\n")


def finish(fig, title, subtitle, name):
    """Same look for every chart."""
    IMAGES.mkdir(exist_ok=True)
    fig.suptitle(title, x=0.03, ha="left", fontsize=14, fontweight="bold")
    fig.text(0.03, 0.9, subtitle, color=MUTED, fontsize=10.5, va="top")
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    fig.savefig(IMAGES / name)
    plt.close(fig)


def draw_models(table):
    fig, ax = plt.subplots(figsize=(8, 3.8))
    table = table.iloc[::-1]
    bars = ax.barh(table["model"], table["within_20_pct"], height=0.55, color=[BLUE, LIGHT_BLUE, LIGHT_BLUE])
    ax.bar_label(bars, fmt="%.0f%%", padding=5)
    ax.set_xticks([])
    ax.tick_params(length=0)
    ax.spines["bottom"].set_visible(False)
    finish(fig, "The best model gets close to the price 6 times out of 10",
           "% of test listings with an estimate within 20% of the real price", "model_comparison.png")


def draw_bands(table):
    values = table["median_difference_pct"]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    bars = ax.bar(table["real_price_eur"].astype(str), values, width=0.6,
                  color=np.where(values < 0, ORANGE, BLUE))
    ax.bar_label(bars, fmt="{:+.0f}%", padding=4)
    ax.axhline(0, color=MUTED, linewidth=1)
    ax.margins(y=0.15)
    ax.set_yticks([])
    ax.tick_params(length=0)
    ax.spines["bottom"].set_visible(False)
    ax.set_xlabel("Real price, euros per night")
    finish(fig, "Expensive listings are underestimated",
           "Typical difference between estimate and real price", "error_by_price.png")


def draw_importance(table):
    table = table.head(8).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    bars = ax.barh([LABELS.get(name, name) for name in table["column"]], table["extra_error_eur"], height=0.6, color=BLUE)
    ax.bar_label(bars, fmt="%.0f €", padding=5)
    ax.set_xticks([])
    ax.tick_params(length=0)
    ax.spines["bottom"].set_visible(False)
    finish(fig, "Location matters most, then size",
           "Extra error, in euros per night, when the model loses this information", "importance.png")
