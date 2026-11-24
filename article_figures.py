"""Draw the article's figures from the stored result files.

    python article_figures.py            # writes article/figures/*.png

Each figure reads its values from reports/*.json, so the charts and the numbers
in the article come from the same place. Nothing is recomputed here.
"""

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"
OUTPUT = ROOT / "article" / "figures"

SURFACE = "#fafafa"  # the site's page background
INK = "#0b0b0b"
SECONDARY = "#52514e"
HAIRLINE = "#e4e3df"
BLUE = "#2a78d6"
ORANGE = "#eb6834"

WIDTH_IN = 6.6  # the article column is 660 px wide
DPI = 200
BAR_POINTS = 11  # bar thickness
MIN_POSITIVES = 17  # detectors with fewer held-out cases are left off the regex chart

KINDS = [
    ("1_enthusiasm_no_musical_item", "Praise that names nothing musical"),
    ("6_belonging_rollcalls", "Belonging: roll-calls, greetings, fan talk"),
    ("8_part_over_whole", "Reacting to one part: timestamp, quoted lyric"),
    ("4_emotional_release", "Emotional release: crying, chills, memories"),
    ("3_recognition_resemblance", "Recognition: sounds like something else"),
    ("7_fans_promoting", "Fans promoting: calls to stream, view counts"),
    ("11_ambivalence", "Ambivalence: both for and against"),
    ("9_asserting_difference", "“This artist is different from the rest”"),
    ("5_bodily_response", "Bodily response: dancing, working out"),
]
ELEMENTS = [
    ("17_element_VOICE", "Voice", False),
    ("17_element_LYRICS", "Lyrics", False),
    ("17_element_RHYTHM", "Rhythm or beat", True),
    ("17_element_FORM", "Sections (intro, chorus, bridge)", False),
    ("17_element_INSTR", "Instruments or production", False),
    ("17_element_MELODY", "Melody", True),
    ("17_element_HARMONY", "Harmony", False),
]
DETECTORS = {
    "1_enthusiasm_no_musical_item": "Praise naming nothing musical",
    "3_recognition_resemblance": "Recognition",
    "4_emotional_release": "Emotional release",
    "6_belonging_rollcalls": "Roll-calls",
    "7_fans_promoting": "Fans promoting",
    "8_part_over_whole": "Part over whole",
    "11_ambivalence": "Ambivalence",
    "17_element_VOICE": "Voice",
    "17_element_RHYTHM": "Rhythm",
    "17_element_LYRICS": "Lyrics",
}
PASSED = "6_belonging_rollcalls"
NEAR_MISSES = {
    "8_part_over_whole": "margin of error dips below the bar",
    "17_element_RHYTHM": "too few cases to judge",
}
# Where a detector's name sits relative to its dot: (x offset, y offset in points, ha, va).
LABEL_RIGHT = (8, 0, "left", "center")
LABEL_LEFT = (-8, 0, "right", "center")
LABEL_ABOVE = (0, 8, "center", "bottom")
LABEL_PLACES = {
    "6_belonging_rollcalls": LABEL_LEFT,
    "8_part_over_whole": LABEL_LEFT,
    "17_element_RHYTHM": LABEL_ABOVE,
}


def main() -> None:
    _apply_style()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results = _read("results.json")["supplement"]["concept_yardsticks"]["concepts"]
    figures = {
        "01_what_comments_do.png": what_comments_do(results),
        "02_parts_of_the_music.png": parts_of_the_music(results),
        "03_replies_to_critics.png": replies_to_critics(_read("census_results.json")),
        "04_critical_exchanges.png": critical_exchanges(_read("exchange_results.json")),
        "05_regex_scores.png": regex_scores(_read("detector_eval.json")),
    }
    for name, figure in figures.items():
        figure.savefig(OUTPUT / name, dpi=DPI)
        plt.close(figure)
        print(f"wrote {OUTPUT / name}")


def what_comments_do(results: dict) -> plt.Figure:
    shares = [_share(results[key]["top_level_non_trivial"]) for key, _ in KINDS]
    return _share_bars(
        title="Half of top-level comments are praise that names nothing musical",
        subtitle="Share of top-level comments, with 95% interval",
        labels=[label for _, label in KINDS],
        shares=shares,
        colors=[BLUE] * len(KINDS),
        label_width=0.46,
    )


def parts_of_the_music(results: dict) -> plt.Figure:
    shares = [_share(results[key]["top_level_non_trivial"]) for key, _, _ in ELEMENTS]
    figure = _share_bars(
        title="Commenters name the voice and the lyrics, almost never the melody",
        subtitle="Share of top-level comments that name each part and say something about it",
        labels=[label for _, label, _ in ELEMENTS],
        shares=shares,
        colors=[ORANGE if expected else BLUE for _, _, expected in ELEMENTS],
        label_width=0.36,
        decimals=2,
        legend=[(ORANGE, "What Adorno expected listeners to speak about most"), (BLUE, "Other parts")],
    )
    return figure


def replies_to_critics(census: dict) -> plt.Figure:
    estimates = census["reply_stage"]["rule_4a"]["all_critical"]["estimates"]
    return _share_bars(
        title="Replies under critics attack the person about five times as often",
        subtitle="Share of replies that are personal attacks, with 95% interval",
        labels=["Under comments critical of the song", "Under matched comments, same songs"],
        shares=[_share(estimates["attacks_critical_parents"], point="estimate"),
                _share(estimates["attacks_control_parents"], point="estimate")],
        colors=[ORANGE, BLUE],
        label_width=0.40,
    )


def critical_exchanges(exchanges: dict) -> plt.Figure:
    counts = exchanges["counts"]["indicators"]
    both = lambda name: counts[name]["exchanges_both_passes"]
    either = lambda name: counts[name]["exchanges_either_pass"]
    rows = [
        ("Exchanges read", exchanges["counts"]["exchanges"], None),
        ("Voice some critique", both("critical_exchange"), None),
        ("Critique the system behind the music", both("system_critique"), None),
        ("One commenter voices the critique alone", both("critics_1"), None),
        ("A second commenter adds to the critique", both("built_in_dialogue"), either("built_in_dialogue")),
        ("A critique no single comment states", both("emergent"), None),
    ]
    figure, ax = _bar_axes(len(rows), label_width=0.44,
                           title="Critique in conversation is mostly one voice",
                           subtitle="Exchanges, counted where both coding passes agree")
    ax.set_xlim(0, rows[0][1] * 1.16)
    for row, (label, low, high) in enumerate(rows):
        _bar(ax, row, high or low, BLUE)
        text = f"{low} to {high}" if high else str(low)
        _row_text(ax, row, label, text, high or low)
    return figure


def regex_scores(evaluation: dict) -> plt.Figure:
    figure = plt.figure(figsize=(WIDTH_IN, 5.0))
    ax = figure.add_axes([0.11, 0.13, 0.85, 0.66])
    _titles(figure, "Only the roll-call pattern passed on unseen comments",
            "Each dot is one regex detector, scored on comments its writer never saw")
    ax.add_patch(Rectangle((0.60, 0.80), 0.40, 0.20, color=BLUE, alpha=0.10, lw=0))
    ax.text(0.612, 0.812, "Pass zone", ha="left", va="bottom", color=SECONDARY, fontsize=8.5)
    for key, name in DETECTORS.items():
        scores = evaluation["concepts"][key]["groups"]["all"]
        if scores["yardstick_positives"] < MIN_POSITIVES:
            continue
        recall, precision = scores["recall"]["estimate"], scores["precision"]["estimate"]
        color = BLUE if key == PASSED else ORANGE
        ax.scatter(recall, precision, s=62, color=color, edgecolor=SURFACE, linewidth=1.6, zorder=3)
        note = f"{name}\n({NEAR_MISSES[key]})" if key in NEAR_MISSES else name
        dx, dy, ha, va = LABEL_PLACES.get(key, LABEL_RIGHT)
        ax.annotate(note, (recall, precision), xytext=(dx, dy), textcoords="offset points",
                    ha=ha, va=va, fontsize=8.5, color=INK, linespacing=1.15)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Recall: share of real cases the pattern found", color=SECONDARY, fontsize=9)
    ax.set_ylabel("Precision: share of its flags that were right", color=SECONDARY, fontsize=9)
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.grid(color=HAIRLINE, linewidth=0.8)
    ax.tick_params(length=0, labelcolor=SECONDARY, labelsize=8.5)
    _legend(ax, [(BLUE, "Passed"), (ORANGE, "Did not pass")], y=1.06)
    return figure


# --- Shared drawing ---------------------------------------------------------------------


def _share_bars(title, subtitle, labels, shares, colors, label_width, decimals=1, legend=None) -> plt.Figure:
    """Horizontal bars of shares, each with its interval and its value written beside it."""
    figure, ax = _bar_axes(len(labels), label_width, title, subtitle, legend_room=bool(legend))
    if legend:
        _legend(ax, legend, y=-0.16)
    ax.set_xlim(0, max(upper for _, _, _, upper in shares) * 1.30)
    for row, (label, (low, high, lower, upper), color) in enumerate(zip(labels, shares, colors)):
        _bar(ax, row, low, color)
        ax.plot([lower, upper], [row, row], color=INK, linewidth=1.1, solid_capstyle="butt", zorder=4)
        value = f"{low:.{decimals}f}%" if round(low, decimals) == round(high, decimals) \
            else f"{low:.{decimals}f}–{high:.{decimals}f}%"
        _row_text(ax, row, label, value, upper)
    return figure


def _share(estimate: dict, point: str = "ht_estimate") -> tuple[float, float, float, float]:
    """(estimate with disputed codes out, with them in, interval lower, interval upper), in percent."""
    return (100 * estimate["unresolved_as_false"][point], 100 * estimate["unresolved_as_true"][point],
            100 * estimate["interval"]["lower"], 100 * estimate["interval"]["upper"])


def _bar_axes(rows: int, label_width: float, title: str, subtitle: str, legend_room: bool = False):
    """A figure with one axes for `rows` horizontal bars; labels sit in the left margin."""
    bottom_in = 0.42 if legend_room else 0.10
    height = 0.85 + bottom_in + 0.36 * rows
    figure = plt.figure(figsize=(WIDTH_IN, height))
    top = 1 - 0.78 / height
    ax = figure.add_axes([label_width, bottom_in / height, 0.97 - label_width, top - bottom_in / height])
    _titles(figure, title, subtitle)
    ax.set_ylim(rows - 0.5, -0.5)
    ax.axis("off")
    return figure, ax


def _titles(figure: plt.Figure, title: str, subtitle: str) -> None:
    height = figure.get_figheight()
    figure.text(0.02, 1 - 0.20 / height, title, fontsize=11.5, fontweight="bold", color=INK, va="top")
    figure.text(0.02, 1 - 0.47 / height, subtitle, fontsize=9, color=SECONDARY, va="top")


def _bar(ax, row: int, value: float, color: str) -> None:
    """A thin bar from zero, square at the baseline and rounded at the data end."""
    if value <= 0:
        return
    axes_points = ax.get_position().width * ax.figure.get_figwidth() * 72
    cap = (BAR_POINTS / 2) * (ax.get_xlim()[1] - ax.get_xlim()[0]) / axes_points
    ax.plot([-cap, max(value - cap, 0)], [row, row], color=color, linewidth=BAR_POINTS,
            solid_capstyle="round", zorder=2)


def _row_text(ax, row: int, label: str, value: str, bar_end: float) -> None:
    ax.text(-0.012, row, label, transform=ax.get_yaxis_transform(), ha="right", va="center",
            fontsize=9, color=INK)
    ax.annotate(value, (bar_end, row), xytext=(6, 0), textcoords="offset points", va="center",
                fontsize=9, color=INK)


def _legend(ax, entries: list[tuple[str, str]], y: float = -0.02) -> None:
    handles = [plt.Line2D([], [], marker="o", linestyle="", color=color, markersize=6) for color, _ in entries]
    ax.legend(handles, [label for _, label in entries], loc="lower right", bbox_to_anchor=(1.0, y),
              frameon=False, fontsize=8.5, labelcolor=SECONDARY, handletextpad=0.2, ncol=len(entries),
              columnspacing=1.2, borderaxespad=0)


def _apply_style() -> None:
    plt.rcParams.update({
        "font.family": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
    })


def _read(name: str) -> dict:
    return json.loads((REPORTS / name).read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
