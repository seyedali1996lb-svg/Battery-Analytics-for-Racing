"""
Reusable Light-Mode Editorial Plotting Module for Battery Racing.

Standardizes visual identity, provenance encoding (Observed vs. Model vs. Assumed),
energy-conservation waterfalls, and break-even sensitivity sweeps across all
simulation figures in accordance with AGENTS.md.
"""

from __future__ import annotations

import os
from typing import Dict, Iterable, List, Optional, Sequence, Tuple, Union

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np


SIMULATION_DISCLAIMER = "Forward Dynamics Simulation Output (Not Constructor Telemetry)"

EDITORIAL_PALETTE: Dict[str, str] = {
    # Surfaces & structure
    "canvas": "#FFFFFF",
    "panel": "#FAFAFA",
    "band_muted": "#F1F5F9",
    "grid": "#E2E8F0",
    "border": "#CBD5E1",
    # Typography
    "ink": "#0F172A",
    "ink_muted": "#475569",
    "ink_subtle": "#64748B",
    # Semantic data colors
    "primary": "#1D4ED8",      # Royal blue (primary model / overtake mode)
    "baseline": "#64748B",     # Neutral slate (standard taper / baseline)
    "kicker": "#B91C1C",       # Editorial crimson (top kicker / critical callout)
    "alert": "#DC2626",        # Red (deficit / cliff / negative delta)
    "positive": "#0F766E",     # Deep teal (regen / gain / safe regime)
    "warning": "#D97706",      # Amber (I^2R & inverter losses / marginal zone)
    "observed": "#0F172A",     # Dark ink (OpenF1 observed data points)
    "assumed": "#7C3AED",      # Muted violet (assumed input parameters)
    # Soft region fills
    "fill_primary": "#DBEAFE",
    "fill_alert": "#FEE2E2",
    "fill_positive": "#CCFBF1",
    "fill_warning": "#FEF3C7",
}

PROVENANCE_STYLES: Dict[str, Dict[str, object]] = {
    "observed": {
        "label": "Observed (OpenF1)",
        "color": EDITORIAL_PALETTE["observed"],
        "marker": "o",
        "markersize": 6.5,
        "linestyle": "None",
        "markerfacecolor": EDITORIAL_PALETTE["observed"],
        "markeredgecolor": "#FFFFFF",
        "markeredgewidth": 0.9,
    },
    "model": {
        "label": "Model Output",
        "color": EDITORIAL_PALETTE["primary"],
        "marker": "None",
        "linewidth": 2.4,
        "linestyle": "-",
    },
    "assumed": {
        "label": "Assumed Input",
        "color": EDITORIAL_PALETTE["assumed"],
        "marker": "D",
        "markersize": 6.0,
        "linestyle": "None",
        "markerfacecolor": "#FFFFFF",
        "markeredgecolor": EDITORIAL_PALETTE["assumed"],
        "markeredgewidth": 1.6,
    },
}


def apply_editorial_style() -> None:
    """Apply Battery Racing light-mode editorial Matplotlib defaults."""
    plt.style.use("default")
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
            "figure.facecolor": EDITORIAL_PALETTE["canvas"],
            "axes.facecolor": EDITORIAL_PALETTE["panel"],
            "axes.edgecolor": EDITORIAL_PALETTE["border"],
            "axes.linewidth": 0.9,
            "axes.labelcolor": EDITORIAL_PALETTE["ink"],
            "xtick.color": EDITORIAL_PALETTE["ink_muted"],
            "ytick.color": EDITORIAL_PALETTE["ink_muted"],
            "grid.color": EDITORIAL_PALETTE["grid"],
            "grid.linewidth": 0.8,
            "legend.frameon": True,
            "legend.facecolor": "#FFFFFF",
            "legend.edgecolor": EDITORIAL_PALETTE["border"],
            "legend.framealpha": 0.95,
        }
    )


def style_editorial_axes(ax: plt.Axes, grid_axis: str = "both") -> plt.Axes:
    """Apply clean editorial spine, background, grid, and tick styling to an Axes."""
    ax.set_facecolor(EDITORIAL_PALETTE["panel"])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(EDITORIAL_PALETTE["border"])
    ax.spines["bottom"].set_color(EDITORIAL_PALETTE["border"])
    ax.tick_params(colors=EDITORIAL_PALETTE["ink_muted"], labelsize=9.8)
    ax.grid(True, axis=grid_axis, color=EDITORIAL_PALETTE["grid"], linestyle="-", linewidth=0.8)
    ax.set_axisbelow(True)
    return ax


def create_editorial_figure(
    nrows: int = 1,
    ncols: int = 1,
    figsize: Tuple[float, float] = (12.0, 8.2),
    height_ratios: Optional[Sequence[float]] = None,
    width_ratios: Optional[Sequence[float]] = None,
    sharex: bool = False,
    sharey: bool = False,
    grid_axis: str = "both",
):
    """Create a light-mode editorial figure with pre-styled axes."""
    apply_editorial_style()
    gridspec_kw = {}
    if height_ratios is not None:
        gridspec_kw["height_ratios"] = list(height_ratios)
    if width_ratios is not None:
        gridspec_kw["width_ratios"] = list(width_ratios)

    fig, axes = plt.subplots(
        nrows,
        ncols,
        figsize=figsize,
        sharex=sharex,
        sharey=sharey,
        gridspec_kw=gridspec_kw or None,
    )
    fig.patch.set_facecolor(EDITORIAL_PALETTE["canvas"])

    if isinstance(axes, np.ndarray):
        for ax in axes.flat:
            style_editorial_axes(ax, grid_axis=grid_axis)
    else:
        style_editorial_axes(axes, grid_axis=grid_axis)

    return fig, axes


def add_editorial_header(
    fig: plt.Figure,
    kicker: str,
    title: str,
    subtitle: Optional[str] = None,
    left: float = 0.06,
    top: float = 0.968,
) -> None:
    """Add a left-aligned editorial header with uppercase kicker, bold title, and muted subtitle."""
    fig.text(
        left,
        top,
        kicker.upper(),
        ha="left",
        va="top",
        fontsize=8.8,
        fontweight="bold",
        color=EDITORIAL_PALETTE["kicker"],
    )
    fig.text(
        left,
        top - 0.024,
        title,
        ha="left",
        va="top",
        fontsize=14.2,
        fontweight="bold",
        color=EDITORIAL_PALETTE["ink"],
    )
    if subtitle:
        fig.text(
            left,
            top - 0.060,
            subtitle,
            ha="left",
            va="top",
            fontsize=9.5,
            color=EDITORIAL_PALETTE["ink_muted"],
        )


def add_editorial_footer(
    fig: plt.Figure,
    source_note: str,
    include_sim_disclaimer: bool = True,
    left: float = 0.06,
    bottom: float = 0.014,
) -> str:
    """Add a clean bottom provenance footer, enforcing the simulation disclaimer by default."""
    parts = []
    if include_sim_disclaimer:
        parts.append(SIMULATION_DISCLAIMER)
    if source_note:
        parts.append(source_note)
    footer_text = "  |  ".join(parts)

    fig.text(
        left,
        bottom,
        footer_text,
        ha="left",
        va="bottom",
        fontsize=8.6,
        color=EDITORIAL_PALETTE["ink_subtle"],
    )
    return footer_text


def add_provenance_legend(
    ax: plt.Axes,
    kinds: Sequence[str] = ("observed", "model", "assumed"),
    loc: str = "upper right",
    fontsize: float = 8.8,
    ncol: int = 1,
):
    """Add a compact legend encoding data provenance (Observed vs. Model vs. Assumed)."""
    handles: List[Line2D] = []
    for kind in kinds:
        if kind not in PROVENANCE_STYLES:
            raise ValueError(f"Unknown provenance kind '{kind}'. Expected one of {list(PROVENANCE_STYLES)}")
        cfg = PROVENANCE_STYLES[kind]
        handles.append(
            Line2D(
                [0],
                [0],
                color=cfg["color"],
                linestyle=cfg.get("linestyle", "-"),
                linewidth=cfg.get("linewidth", 0.0),
                marker=cfg.get("marker", "None"),
                markersize=cfg.get("markersize", 6.0),
                markerfacecolor=cfg.get("markerfacecolor", cfg["color"]),
                markeredgecolor=cfg.get("markeredgecolor", cfg["color"]),
                markeredgewidth=cfg.get("markeredgewidth", 1.0),
                label=cfg["label"],
            )
        )
    return ax.legend(handles=handles, loc=loc, fontsize=fontsize, ncol=ncol, frameon=True)


def find_breakeven_x(
    x: Sequence[float],
    y: Sequence[float],
    threshold: float = 0.0,
) -> Optional[float]:
    """
    Find the first linearly interpolated x where y(x) crosses `threshold`.
    Returns None if y never crosses or touches `threshold`.
    """
    x_arr = np.asarray(x, dtype=float)
    y_arr = np.asarray(y, dtype=float) - float(threshold)
    if x_arr.size == 0 or x_arr.size != y_arr.size:
        raise ValueError("x and y must be non-empty sequences of equal length.")

    exact_idx = np.where(np.isclose(y_arr, 0.0, atol=1e-12))[0]
    if exact_idx.size > 0:
        return float(x_arr[exact_idx[0]])

    for i in range(len(y_arr) - 1):
        y0, y1 = y_arr[i], y_arr[i + 1]
        if (y0 < 0.0 < y1) or (y0 > 0.0 > y1):
            frac = -y0 / (y1 - y0)
            return float(x_arr[i] + frac * (x_arr[i + 1] - x_arr[i]))
    return None


def plot_energy_waterfall(
    ax: plt.Axes,
    steps: Sequence[Tuple[str, float, str]],
    unit: str = "MJ",
    end_label: str = "End SoC",
    tolerance: float = 0.02,
    title: Optional[str] = None,
    bar_width: float = 0.56,
) -> Dict[str, float]:
    """
    Render an energy-conservation waterfall chart on `ax`.

    Parameters
    ----------
    steps:
        Sequence of `(label, value, kind)` tuples where `kind` is:
        - `"total"`: absolute energy state (first item = starting state; optional last item = ending state).
        - `"delta"`: positive (regen/gain, teal) or negative (deployment, red) energy change.
        - `"loss"`: explicit internal/inverter dissipation (negative value, amber).
    tolerance:
        Maximum allowed closure discrepancy when an explicit ending `"total"` is provided.

    Returns
    -------
    dict with `"start"`, `"end"`, and `"net_delta"`.
    """
    if not steps:
        raise ValueError("steps must not be empty.")

    parsed = list(steps)
    first_label, first_val, first_kind = parsed[0]
    if first_kind != "total":
        raise ValueError("First waterfall step must have kind='total' (starting energy state).")

    has_explicit_end = len(parsed) > 1 and parsed[-1][2] == "total"
    middle_steps = parsed[1:-1] if has_explicit_end else parsed[1:]

    running = float(first_val)
    for _, val, kind in middle_steps:
        if kind not in ("delta", "loss"):
            raise ValueError(f"Intermediate waterfall step kind must be 'delta' or 'loss', got '{kind}'.")
        running += float(val)

    if has_explicit_end:
        declared_end = float(parsed[-1][1])
        if abs(running - declared_end) > tolerance:
            raise ValueError(
                f"Energy waterfall does not close: start + deltas = {running:.4f} {unit}, "
                f"but declared end = {declared_end:.4f} {unit} (tolerance {tolerance})."
            )
        final_steps = parsed
        end_val = declared_end
    else:
        end_val = running
        final_steps = parsed + [(end_label, end_val, "total")]

    style_editorial_axes(ax, grid_axis="y")

    n = len(final_steps)
    xs = np.arange(n)
    cur = 0.0
    tops: List[float] = []
    bottoms: List[float] = []

    for idx, (label, val, kind) in enumerate(final_steps):
        val_f = float(val)
        if kind == "total":
            bottom = min(0.0, val_f)
            height = abs(val_f)
            color = EDITORIAL_PALETTE["primary"] if idx == 0 else EDITORIAL_PALETTE["ink"]
            cur = val_f
            val_text = f"{val_f:.2f}"
        else:
            bottom = cur if val_f >= 0.0 else cur + val_f
            height = abs(val_f)
            if kind == "loss":
                color = EDITORIAL_PALETTE["warning"]
            elif val_f >= 0.0:
                color = EDITORIAL_PALETTE["positive"]
            else:
                color = EDITORIAL_PALETTE["alert"]
            cur += val_f
            val_text = f"{val_f:+.2f}"

        ax.bar(xs[idx], height, bottom=bottom, width=bar_width, color=color, edgecolor="none", zorder=3)
        top = bottom + height
        tops.append(top)
        bottoms.append(bottom)

        # Direct value label above or below bar
        if kind == "total" or val_f >= 0.0:
            ax.text(
                xs[idx],
                top,
                f" {val_text}",
                ha="center",
                va="bottom",
                fontsize=9.0,
                fontweight="bold",
                color=color,
                clip_on=False,
            )
        else:
            ax.text(
                xs[idx],
                bottom,
                val_text,
                ha="center",
                va="top",
                fontsize=9.0,
                fontweight="bold",
                color=color,
                clip_on=False,
            )

        # Connector line to next bar
        if idx < n - 1:
            ax.plot(
                [xs[idx] + bar_width * 0.5, xs[idx + 1] - bar_width * 0.5],
                [cur, cur],
                color=EDITORIAL_PALETTE["border"],
                linewidth=1.0,
                linestyle="--",
                zorder=2,
            )

    ax.axhline(0.0, color=EDITORIAL_PALETTE["ink_muted"], linewidth=0.9, zorder=2)
    ax.set_xticks(xs)
    ax.set_xticklabels([s[0] for s in final_steps], fontsize=9.2, color=EDITORIAL_PALETTE["ink"])
    ax.set_ylabel(f"Energy ({unit})", fontsize=10.5, fontweight="bold", color=EDITORIAL_PALETTE["ink"])

    y_max = max(tops) if tops else 1.0
    y_min = min(bottoms + [0.0])
    span = max(y_max - y_min, 0.5)
    ax.set_ylim(y_min - 0.14 * span, y_max + 0.18 * span)

    if title:
        ax.set_title(title, loc="left", fontsize=11.0, fontweight="bold", color=EDITORIAL_PALETTE["ink"], pad=8)

    return {
        "start": float(first_val),
        "end": float(end_val),
        "net_delta": float(end_val - float(first_val)),
    }


def plot_breakeven_curve(
    ax: plt.Axes,
    x: Sequence[float],
    y: Sequence[float],
    threshold: float = 0.0,
    xlabel: str = "",
    ylabel: str = "",
    curve_label: str = "Model Sensitivity Sweep",
    threshold_label: str = "Break-Even Threshold",
    safe_above: bool = True,
    x_unit: str = "",
    callout_prefix: str = "Break-even",
    highlight_points: Optional[Sequence[Tuple[float, float, str, str]]] = None,
    title: Optional[str] = None,
) -> Optional[float]:
    """
    Plot a sensitivity curve with shaded safe/deficit zones and an annotated break-even crossing.

    Parameters
    ----------
    highlight_points:
        Optional sequence of `(px, py, label, provenance_kind)` tuples where
        `provenance_kind` is `"observed"`, `"model"`, or `"assumed"`.

    Returns
    -------
    The linearly interpolated break-even x-coordinate, or None if no crossing occurs.
    """
    x_arr = np.asarray(x, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    style_editorial_axes(ax, grid_axis="both")

    ax.plot(
        x_arr,
        y_arr,
        color=EDITORIAL_PALETTE["primary"],
        linewidth=2.5,
        label=curve_label,
        zorder=4,
    )
    ax.axhline(
        threshold,
        color=EDITORIAL_PALETTE["ink_muted"],
        linewidth=1.1,
        linestyle="--",
        label=threshold_label,
        zorder=3,
    )

    if safe_above:
        ax.fill_between(
            x_arr,
            y_arr,
            threshold,
            where=(y_arr >= threshold),
            interpolate=True,
            color=EDITORIAL_PALETTE["fill_positive"],
            alpha=0.55,
            zorder=1,
        )
        ax.fill_between(
            x_arr,
            y_arr,
            threshold,
            where=(y_arr < threshold),
            interpolate=True,
            color=EDITORIAL_PALETTE["fill_alert"],
            alpha=0.55,
            zorder=1,
        )
    else:
        ax.fill_between(
            x_arr,
            y_arr,
            threshold,
            where=(y_arr <= threshold),
            interpolate=True,
            color=EDITORIAL_PALETTE["fill_positive"],
            alpha=0.55,
            zorder=1,
        )
        ax.fill_between(
            x_arr,
            y_arr,
            threshold,
            where=(y_arr > threshold),
            interpolate=True,
            color=EDITORIAL_PALETTE["fill_alert"],
            alpha=0.55,
            zorder=1,
        )

    be_x = find_breakeven_x(x_arr, y_arr, threshold=threshold)
    if be_x is not None:
        ax.axvline(be_x, color=EDITORIAL_PALETTE["kicker"], linewidth=1.1, linestyle=":", zorder=3)
        ax.scatter(
            [be_x],
            [threshold],
            color=EDITORIAL_PALETTE["kicker"],
            s=46,
            zorder=6,
            edgecolors="#FFFFFF",
            linewidths=1.0,
        )
        unit_suffix = f" {x_unit}" if x_unit else ""
        x_span = float(np.max(x_arr) - np.min(x_arr)) or 1.0
        y_span = float(np.max(y_arr) - np.min(y_arr)) or 1.0
        dx = 0.08 * x_span if be_x < (np.min(x_arr) + 0.65 * x_span) else -0.26 * x_span
        dy = 0.16 * y_span
        ax.annotate(
            f"{callout_prefix}: {be_x:.2f}{unit_suffix}",
            xy=(be_x, threshold),
            xytext=(be_x + dx, threshold + dy),
            arrowprops=dict(arrowstyle="->", color=EDITORIAL_PALETTE["kicker"], lw=1.3),
            fontsize=9.2,
            fontweight="bold",
            color=EDITORIAL_PALETTE["kicker"],
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#FFFFFF", edgecolor="#FCA5A5", lw=1.0),
            zorder=7,
        )

    if highlight_points:
        for px, py, plabel, pkind in highlight_points:
            cfg = PROVENANCE_STYLES.get(pkind, PROVENANCE_STYLES["assumed"])
            ax.plot(
                [px],
                [py],
                color=cfg["color"],
                marker=cfg.get("marker", "o"),
                markersize=cfg.get("markersize", 6.5),
                markerfacecolor=cfg.get("markerfacecolor", cfg["color"]),
                markeredgecolor=cfg.get("markeredgecolor", cfg["color"]),
                markeredgewidth=cfg.get("markeredgewidth", 1.2),
                linestyle="None",
                label=plabel,
                zorder=6,
            )

    if xlabel:
        ax.set_xlabel(xlabel, fontsize=10.5, fontweight="bold", color=EDITORIAL_PALETTE["ink"])
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=10.5, fontweight="bold", color=EDITORIAL_PALETTE["ink"])
    if title:
        ax.set_title(title, loc="left", fontsize=11.0, fontweight="bold", color=EDITORIAL_PALETTE["ink"], pad=8)

    ax.legend(loc="best", fontsize=8.8, frameon=True)
    return be_x


def save_editorial_figure(
    fig: plt.Figure,
    output_path: str,
    dpi: int = 220,
    tight_rect: Tuple[float, float, float, float] = (0.0, 0.04, 1.0, 0.87),
) -> str:
    """Finalize layout, save figure to `output_path`, and close it cleanly."""
    fig.tight_layout(rect=list(tight_rect))
    parent = os.path.dirname(output_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    fig.savefig(output_path, dpi=dpi, facecolor=fig.get_facecolor())
    plt.close(fig)
    return output_path
