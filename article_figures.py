"""Draw the article's figures from the stored result files.

    python article_figures.py                     # writes article/figures/*.png
    python article_figures.py --out-dir /tmp/out  # writes to a custom directory

Each figure reads its values from reports/*.json, so the charts and the numbers
in the article come from the same place. Nothing is recomputed here.
"""

from __future__ import annotations

import argparse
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
MUTED = "#b7b5ae"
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
LABEL_PLACES = {
    "6_belonging_rollcalls": (0, -10, "center", "top"),
    "8_part_over_whole": (-18, 0, "right", "center"),
    "17_element_RHYTHM": (-10, -5, "right", "top"),
}

SHORT_ARTISTS = {
    "W Sound (Beéle Westcol Ovy On The Drums)": "W Sound et al.",
    "Bad Bunny ft. Omar Courtz & Dei V": "Bad Bunny et al.",
}

CRITIQUE_CODES = [
    ("critique_SAMENESS", "Sameness / formulaic", False),
    ("critique_PROMOTION", "Promotion & hype", True),
    ("critique_COMMODITY", "Commodity / profit", True),
    ("critique_CONTROL", "Industry / label control", True),
    ("critique_DEPENDENCE", "Listener dependence", True),
    ("critique_FALSE_DIFFERENCE", "Manufactured difference", False),
    ("critique_LABOUR", "Artist treatment / labour", True),
]


def generate_all(out_dir: Path | str | None = None) -> list[Path]:
    """Render all 8 figures from reports/*.json into `out_dir` (default: article/figures)."""
    _apply_style()
    target = Path(out_dir) if out_dir is not None else OUTPUT
    target.mkdir(parents=True, exist_ok=True)
    full_results = _read("results.json")
    concepts = full_results["supplement"]["concept_yardsticks"]["concepts"]
    exchanges = _read("exchange_results.json")
    figures = {
        "01_what_comments_do.png": what_comments_do(concepts),
        "02_parts_of_the_music.png": parts_of_the_music(concepts),
        "03_replies_to_critics.png": replies_to_critics(_read("census_results.json")),
        "04_critical_exchanges.png": critical_exchanges(exchanges),
        "05_regex_scores.png": regex_scores(_read("detector_eval.json")),
        "06_toplevel_vs_replies.png": toplevel_vs_replies(full_results),
        "07_rollcalls_by_song.png": rollcalls_by_song(_read("detector_results.json")),
        "08_exchange_critique_anatomy.png": exchange_critique_anatomy(exchanges),
    }
    written: list[Path] = []
    for name, figure in figures.items():
        path = target / name
        figure.savefig(path, dpi=DPI)
        plt.close(figure)
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Render all article figures from reports/*.json.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Directory to write PNGs (defaults to article/figures).",
    )
    args = parser.parse_args(argv)
    for path in generate_all(out_dir=args.out_dir):
        print(f"wrote {path}")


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
    return _share_bars(
        title="Commenters name the voice and the lyrics, almost never the melody",
        subtitle="Share of top-level comments that name each part and say something about it",
        labels=[label for _, label, _ in ELEMENTS],
        shares=shares,
        colors=[ORANGE if expected else BLUE for _, _, expected in ELEMENTS],
        label_width=0.36,
        decimals=2,
        legend=[(ORANGE, "What Adorno expected listeners to speak about most"), (BLUE, "Other parts")],
    )


def replies_to_critics(census: dict) -> plt.Figure:
    estimates = census["reply_stage"]["rule_4a"]["all_critical"]["estimates"]
    return _share_bars(
        title="Replies under critics attack the person about five times as often",
        subtitle="Share of replies that are personal attacks, with 95% interval",
        labels=["Under comments critical of the song", "Under matched comments, same songs"],
        shares=[
            _share(estimates["attacks_critical_parents"], point="estimate"),
            _share(estimates["attacks_control_parents"], point="estimate"),
        ],
        colors=[ORANGE, BLUE],
        label_width=0.40,
    )


def critical_exchanges(exchanges: dict) -> plt.Figure:
    """Two-tier horizontal bar chart separating exchange funnel from voice structure."""
    counts = exchanges["counts"]["indicators"]
    both = lambda name: counts[name]["exchanges_both_passes"]
    either = lambda name: counts[name]["exchanges_either_pass"]

    funnel = [
        ("Exchanges read", exchanges["counts"]["exchanges"], None, MUTED),
        ("Voice some critique", both("critical_exchange"), None, BLUE),
        ("Critique the system behind the music", both("system_critique"), None, BLUE),
    ]
    structure = [
        ("One commenter voices the critique alone", both("critics_1"), None, ORANGE),
        ("A second commenter adds to the critique", both("built_in_dialogue"), either("built_in_dialogue"), BLUE),
        ("A critique no single comment states", both("emergent"), None, BLUE),
    ]

    # Row coordinates with clean section headers and a divider gap between groups.
    funnel_ys = [0.6, 1.6, 2.6]
    divider_y = 3.35
    structure_header_y = 3.90
    structure_ys = [4.55, 5.55, 6.55]
    max_y = 7.15

    label_width = 0.44
    height = 3.55
    figure = plt.figure(figsize=(WIDTH_IN, height))
    top = 1 - 0.78 / height
    bottom = 0.14 / height
    ax = figure.add_axes([label_width, bottom, 0.96 - label_width, top - bottom])
    _titles(
        figure,
        "Critique in conversation is mostly one voice",
        "Exchanges, counted where both coding passes agree",
    )
    ax.set_xlim(0, funnel[0][1] * 1.18)
    ax.set_ylim(max_y, -0.35)
    ax.axis("off")

    ax.text(
        -0.012,
        -0.05,
        "EXCHANGE FUNNEL",
        transform=ax.get_yaxis_transform(),
        ha="right",
        va="center",
        fontsize=7.5,
        fontweight="bold",
        color=SECONDARY,
    )
    for y, (label, low, high, color) in zip(funnel_ys, funnel):
        _bar(ax, y, low, color)
        _row_text(ax, y, label, str(low), low)

    ax.plot(
        [-label_width / (0.96 - label_width) + 0.04, 1.0],
        [divider_y, divider_y],
        transform=ax.get_yaxis_transform(),
        color=HAIRLINE,
        linewidth=1.0,
        clip_on=False,
    )

    ax.text(
        -0.012,
        structure_header_y,
        "HOW CRITIQUE IS VOICED",
        transform=ax.get_yaxis_transform(),
        ha="right",
        va="center",
        fontsize=7.5,
        fontweight="bold",
        color=SECONDARY,
    )
    for y, (label, low, high, color) in zip(structure_ys, structure):
        _bar(ax, y, low, color)
        if high is not None and high > low:
            ax.plot([low, high], [y, y], color=INK, linewidth=1.3, solid_capstyle="butt", zorder=4)
            text = f"{low} to {high}"
            end_x = high
        else:
            text = str(low)
            end_x = low
        _row_text(ax, y, label, text, end_x)

    return figure


def regex_scores(evaluation: dict) -> plt.Figure:
    figure = plt.figure(figsize=(WIDTH_IN, 5.05))
    ax = figure.add_axes([0.11, 0.13, 0.85, 0.66])
    _titles(
        figure,
        "Only the roll-call pattern passed on unseen comments",
        "Each dot is one regex detector, scored on comments its writer never saw",
    )
    ax.add_patch(Rectangle((0.60, 0.80), 0.40, 0.20, color=BLUE, alpha=0.10, lw=0))
    ax.text(0.614, 0.982, "Pass zone", ha="left", va="top", color=SECONDARY, fontsize=8.5)
    for key, name in DETECTORS.items():
        scores = evaluation["concepts"][key]["groups"]["all"]
        if scores["yardstick_positives"] < MIN_POSITIVES:
            continue
        recall, precision = scores["recall"]["estimate"], scores["precision"]["estimate"]
        color = BLUE if key == PASSED else ORANGE
        ax.scatter(recall, precision, s=62, color=color, edgecolor=SURFACE, linewidth=1.6, zorder=3)
        note = f"{name}\n({NEAR_MISSES[key]})" if key in NEAR_MISSES else name
        dx, dy, ha, va = LABEL_PLACES.get(key, LABEL_RIGHT)
        arrowprops = None
        if key == "8_part_over_whole":
            arrowprops = dict(arrowstyle="-", color=MUTED, lw=0.8, shrinkA=2, shrinkB=5)
        ax.annotate(
            note,
            (recall, precision),
            xytext=(dx, dy),
            textcoords="offset points",
            ha=ha,
            va=va,
            fontsize=8.3,
            color=INK,
            linespacing=1.15,
            arrowprops=arrowprops,
        )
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


def toplevel_vs_replies(results: dict) -> plt.Figure:
    """Grouped horizontal bars comparing top-level comments vs. replies across 5 behaviours."""
    concepts = results["supplement"]["concept_yardsticks"]["concepts"]
    descriptive = results["descriptive"]
    items = [
        (
            "Praise naming nothing musical",
            _share(concepts["1_enthusiasm_no_musical_item"]["top_level_non_trivial"]),
            _share(concepts["1_enthusiasm_no_musical_item"]["replies_non_trivial"]),
            1,
        ),
        (
            "Belonging & roll-calls",
            _share(concepts["6_belonging_rollcalls"]["top_level_non_trivial"]),
            _share(concepts["6_belonging_rollcalls"]["replies_non_trivial"]),
            1,
        ),
        (
            "Emotional release",
            _share(concepts["4_emotional_release"]["top_level_non_trivial"]),
            _share(concepts["4_emotional_release"]["replies_non_trivial"]),
            1,
        ),
        (
            "Argument / debate (primary mode)",
            _share(descriptive["top_level_non_trivial"]["mode"]["ARGUE"]),
            _share(descriptive["replies_non_trivial"]["mode"]["ARGUE"]),
            1,
        ),
        (
            "Music analysis",
            _share(concepts["15_analysing_music"]["top_level_non_trivial"]),
            _share(concepts["15_analysing_music"]["replies_non_trivial"]),
            2,
        ),
    ]

    label_width = 0.37
    height = 4.15
    figure = plt.figure(figsize=(WIDTH_IN, height))
    top = 1 - 0.86 / height
    bottom = 0.56 / height
    ax = figure.add_axes([label_width, bottom, 0.96 - label_width, top - bottom])
    _titles(
        figure,
        "Top-level comments praise; replies gather and roll-call",
        "Weighted share of comments with words (95% interval), top-level vs. replies",
    )

    max_val = max(max(t[3], r[3]) for _, t, r, _ in items)
    ax.set_xlim(0, max_val * 1.28)
    ax.set_ylim(len(items) - 0.4, -0.6)
    ax.axis("off")

    offset = 0.19
    bar_pts = 8.0
    for idx, (label, top_s, rep_s, decimals) in enumerate(items):
        ax.text(
            -0.015,
            idx,
            label,
            transform=ax.get_yaxis_transform(),
            ha="right",
            va="center",
            fontsize=9,
            color=INK,
        )
        for dy, (low, high, lower, upper), color in [
            (-offset, top_s, BLUE),
            (offset, rep_s, ORANGE),
        ]:
            y = idx + dy
            _bar(ax, y, low, color, bar_points=bar_pts)
            ax.plot([lower, upper], [y, y], color=INK, linewidth=1.0, solid_capstyle="butt", zorder=4)
            val = (
                f"{low:.{decimals}f}%"
                if round(low, decimals) == round(high, decimals)
                else f"{low:.{decimals}f}–{high:.{decimals}f}%"
            )
            ax.annotate(
                val,
                (upper, y),
                xytext=(5, 0),
                textcoords="offset points",
                va="center",
                fontsize=8.2,
                color=INK,
            )
        if idx < len(items) - 1:
            ax.plot(
                [-label_width / (0.96 - label_width) + 0.03, 1.0],
                [idx + 0.5, idx + 0.5],
                transform=ax.get_yaxis_transform(),
                color=HAIRLINE,
                linewidth=0.7,
                clip_on=False,
            )

    _legend(ax, [(BLUE, "Top-level comments"), (ORANGE, "Replies")], y=-0.10)
    figure.text(
        0.02,
        0.025,
        "Source: reports/results.json (stratified sample, n = 1,999). Ranges show unresolved rater disagreements counted out vs. in.",
        fontsize=7.3,
        color=SECONDARY,
        va="bottom",
    )
    return figure


def rollcalls_by_song(detector_results: dict) -> plt.Figure:
    """Horizontal dumbbell chart of Tier A roll-call detector hits across all 15 songs."""
    rollcall = detector_results["concepts"]["6_belonging_rollcalls"]
    by_song = rollcall["tier_a_breakdowns"]["by_song"]
    rows = sorted(by_song.items(), key=lambda kv: kv[1]["replies"]["share"], reverse=True)

    height = 5.95
    label_width = 0.43
    figure = plt.figure(figsize=(WIDTH_IN, height))
    top = 1 - 0.96 / height
    bottom = 0.92 / height
    ax = figure.add_axes([label_width, bottom, 0.96 - label_width, top - bottom])
    _titles(
        figure,
        "Roll-call traffic varies twentyfold across songs, driven by replies",
        "Share of comments flagged by the Tier A roll-call detector, sorted by reply share",
    )

    ax.set_xlim(0, 62)
    ax.set_ylim(len(rows) - 0.45, -0.55)
    ax.xaxis.grid(True, color=HAIRLINE, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_xticks([0, 10, 20, 30, 40, 50, 60])
    ax.set_xticklabels(["0%", "10%", "20%", "30%", "40%", "50%", "60%"])
    ax.set_yticks([])
    ax.tick_params(axis="x", length=0, labelcolor=SECONDARY, labelsize=8.3, pad=4)

    for idx, (song, info) in enumerate(rows):
        top_pct = 100 * info["top_level"]["share"]
        rep_pct = 100 * info["replies"]["share"]
        artist = SHORT_ARTISTS.get(info["artists"], info["artists"])

        ax.text(
            -0.015,
            idx,
            f"{song}  ·  {artist}",
            transform=ax.get_yaxis_transform(),
            ha="right",
            va="center",
            fontsize=8.2,
            color=INK,
        )
        ax.plot([top_pct, rep_pct], [idx, idx], color="#cfcdc7", linewidth=2.2, zorder=2)
        ax.scatter(top_pct, idx, s=44, color=BLUE, edgecolor=SURFACE, linewidth=0.9, zorder=3)
        ax.scatter(rep_pct, idx, s=44, color=ORANGE, edgecolor=SURFACE, linewidth=0.9, zorder=4)

        hi_pct = max(top_pct, rep_pct)
        lo_pct = min(top_pct, rep_pct)
        if abs(rep_pct - top_pct) >= 4.5 and lo_pct >= 6.0:
            ax.annotate(
                f"{lo_pct:.1f}%",
                (lo_pct, idx),
                xytext=(-6, 0),
                textcoords="offset points",
                ha="right",
                va="center",
                fontsize=7.6,
                color=SECONDARY,
            )
            ax.annotate(
                f"{hi_pct:.1f}%",
                (hi_pct, idx),
                xytext=(6, 0),
                textcoords="offset points",
                ha="left",
                va="center",
                fontsize=7.8,
                color=INK,
            )
        else:
            # Close pair near zero: display both cleanly on the right without crowding the y-axis.
            ax.annotate(
                f"{top_pct:.1f}% top · {rep_pct:.1f}% rep",
                (hi_pct, idx),
                xytext=(6, 0),
                textcoords="offset points",
                ha="left",
                va="center",
                fontsize=7.5,
                color=SECONDARY,
            )

    _legend(ax, [(BLUE, "Top-level comments"), (ORANGE, "Replies")], y=1.015)
    figure.text(
        0.02,
        0.024,
        "Raw Tier A detector hit shares (held-out precision 0.82, recall 0.90), not corrected estimates.\n"
        "Caveat: language and artist are confounded—six of the 15 songs are by one Spanish-language artist (Bad Bunny).",
        fontsize=7.3,
        color=SECONDARY,
        va="bottom",
        linespacing=1.35,
    )
    return figure


def exchange_critique_anatomy(exchanges: dict) -> plt.Figure:
    """Two-panel chart inside the 211 critical exchanges: critique codes, origin, and responses."""
    ind = exchanges["counts"]["indicators"]
    cm_first = exchanges["agreement"]["fields"]["first_in"]["confusion_matrix"]

    total_crit = ind["critical_exchange"]["exchanges_both_passes"]
    first_reply = cm_first["REPLY"]["REPLY"]
    first_top = cm_first["TOP"]["TOP"]

    resp_personal_both = ind["response_PERSONAL"]["exchanges_both_passes"] + ind["response_BOTH"]["exchanges_both_passes"]
    resp_reasons = ind["response_REASONS"]["exchanges_both_passes"]
    resp_none_or_unres = total_crit - resp_personal_both - resp_reasons

    height = 4.35
    figure = plt.figure(figsize=(WIDTH_IN, height))
    _titles(
        figure,
        "Inside the 211 critical exchanges: sameness dominates, replies start it",
        "Counts where both coding passes agree (critique codes can co-occur)",
    )

    top = 1 - 0.96 / height
    bottom = 0.66 / height
    panel_h = top - bottom

    # Left panel: 7 critique codes
    ax_left = figure.add_axes([0.23, bottom, 0.29, panel_h])
    ax_left.set_xlim(0, 198)
    ax_left.set_ylim(len(CRITIQUE_CODES) - 0.4, -0.75)
    ax_left.axis("off")
    ax_left.text(
        -0.02,
        -0.55,
        "CRITIQUE CODES VOICED",
        transform=ax_left.get_yaxis_transform(),
        ha="left",
        va="center",
        fontsize=7.6,
        fontweight="bold",
        color=SECONDARY,
    )
    for row, (key, label, is_system) in enumerate(CRITIQUE_CODES):
        val = ind[key]["exchanges_both_passes"]
        color = ORANGE if is_system else BLUE
        _bar(ax_left, row, val, color, bar_points=9.5)
        ax_left.text(
            -0.03,
            row,
            label,
            transform=ax_left.get_yaxis_transform(),
            ha="right",
            va="center",
            fontsize=8.3,
            color=INK,
        )
        ax_left.annotate(
            str(val),
            (val, row),
            xytext=(5, 0),
            textcoords="offset points",
            va="center",
            fontsize=8.3,
            color=INK,
        )

    # Vertical hairline separating panels
    sep = plt.Line2D([0.555, 0.555], [bottom, top], transform=figure.transFigure, color=HAIRLINE, lw=1.0)
    figure.add_artist(sep)

    # Right panel: origin (top) + responses (bottom)
    ax_right = figure.add_axes([0.74, bottom, 0.22, panel_h])
    ax_right.set_xlim(0, 238)
    ax_right.set_ylim(6.6, -0.75)
    ax_right.axis("off")

    ax_right.text(
        -0.02,
        -0.55,
        "WHERE CRITIQUE STARTS",
        transform=ax_right.get_yaxis_transform(),
        ha="left",
        va="center",
        fontsize=7.6,
        fontweight="bold",
        color=SECONDARY,
    )
    starts = [
        (0.25, "In a reply", first_reply, BLUE),
        (1.20, "In top-level", first_top, MUTED),
    ]
    for y, label, val, color in starts:
        _bar(ax_right, y, val, color, bar_points=9.5)
        ax_right.text(
            -0.04,
            y,
            label,
            transform=ax_right.get_yaxis_transform(),
            ha="right",
            va="center",
            fontsize=8.3,
            color=INK,
        )
        ax_right.annotate(
            f"{val}",
            (val, y),
            xytext=(5, 0),
            textcoords="offset points",
            va="center",
            fontsize=8.3,
            color=INK,
        )

    ax_right.plot(
        [-0.78, 1.0],
        [2.20, 2.20],
        transform=ax_right.get_yaxis_transform(),
        color=HAIRLINE,
        linewidth=0.9,
        clip_on=False,
    )

    ax_right.text(
        -0.02,
        2.85,
        "HOW OTHERS ANSWER",
        transform=ax_right.get_yaxis_transform(),
        ha="left",
        va="center",
        fontsize=7.6,
        fontweight="bold",
        color=SECONDARY,
    )
    answers = [
        (3.70, "Personal / both", resp_personal_both, ORANGE),
        (4.65, "Reasons only", resp_reasons, BLUE),
        (5.60, "None / unresolved", resp_none_or_unres, MUTED),
    ]
    for y, label, val, color in answers:
        _bar(ax_right, y, val, color, bar_points=9.5)
        ax_right.text(
            -0.04,
            y,
            label,
            transform=ax_right.get_yaxis_transform(),
            ha="right",
            va="center",
            fontsize=8.3,
            color=INK,
        )
        ax_right.annotate(
            f"{val}",
            (val, y),
            xytext=(5, 0),
            textcoords="offset points",
            va="center",
            fontsize=8.3,
            color=INK,
        )

    # Compact legend + footnote at bottom
    handles = [
        plt.Line2D([], [], marker="o", linestyle="", color=ORANGE, markersize=5.5),
        plt.Line2D([], [], marker="o", linestyle="", color=BLUE, markersize=5.5),
    ]
    figure.legend(
        handles,
        ["System critique (70 exchanges total)", "Sameness / manufactured difference"],
        loc="lower left",
        bbox_to_anchor=(0.015, 0.085),
        frameon=False,
        fontsize=7.8,
        labelcolor=SECONDARY,
        handletextpad=0.25,
        ncol=2,
        columnspacing=1.2,
    )
    figure.text(
        0.02,
        0.022,
        "Source: reports/exchange_results.json (n = 359 read; 211 critical in both passes). “Personal / both” sums PERSONAL (25) and BOTH (20).",
        fontsize=7.2,
        color=SECONDARY,
        va="bottom",
    )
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
        value = (
            f"{low:.{decimals}f}%"
            if round(low, decimals) == round(high, decimals)
            else f"{low:.{decimals}f}–{high:.{decimals}f}%"
        )
        _row_text(ax, row, label, value, upper)
    return figure


def _share(estimate: dict, point: str = "ht_estimate") -> tuple[float, float, float, float]:
    """(estimate with disputed codes out, with them in, interval lower, interval upper), in percent."""
    return (
        100 * estimate["unresolved_as_false"][point],
        100 * estimate["unresolved_as_true"][point],
        100 * estimate["interval"]["lower"],
        100 * estimate["interval"]["upper"],
    )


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


def _bar(ax, row: float, value: float, color: str, bar_points: float = BAR_POINTS) -> None:
    """A thin bar from zero, square at the baseline and rounded at the data end."""
    if value <= 0:
        return
    axes_points = ax.get_position().width * ax.figure.get_figwidth() * 72
    cap = (bar_points / 2) * (ax.get_xlim()[1] - ax.get_xlim()[0]) / axes_points
    ax.plot(
        [-cap, max(value - cap, 0)],
        [row, row],
        color=color,
        linewidth=bar_points,
        solid_capstyle="round",
        zorder=2,
    )


def _row_text(ax, row: float, label: str, value: str, bar_end: float) -> None:
    ax.text(
        -0.012,
        row,
        label,
        transform=ax.get_yaxis_transform(),
        ha="right",
        va="center",
        fontsize=9,
        color=INK,
    )
    ax.annotate(
        value,
        (bar_end, row),
        xytext=(6, 0),
        textcoords="offset points",
        va="center",
        fontsize=9,
        color=INK,
    )


def _legend(ax, entries: list[tuple[str, str]], y: float = -0.02) -> None:
    handles = [plt.Line2D([], [], marker="o", linestyle="", color=color, markersize=6) for color, _ in entries]
    ax.legend(
        handles,
        [label for _, label in entries],
        loc="lower right",
        bbox_to_anchor=(1.0, y),
        frameon=False,
        fontsize=8.5,
        labelcolor=SECONDARY,
        handletextpad=0.2,
        ncol=len(entries),
        columnspacing=1.2,
        borderaxespad=0,
    )


def _apply_style() -> None:
    plt.rcParams.update(
        {
            "font.family": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.spines.bottom": False,
        }
    )


def _read(name: str) -> dict:
    return json.loads((REPORTS / name).read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
