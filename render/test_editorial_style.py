"""Unit and smoke tests for render/editorial_style.py."""

import os
import sys
import tempfile
import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from render.editorial_style import (
    EDITORIAL_PALETTE,
    PROVENANCE_STYLES,
    SIMULATION_DISCLAIMER,
    add_editorial_footer,
    add_editorial_header,
    add_provenance_legend,
    create_editorial_figure,
    find_breakeven_x,
    plot_breakeven_curve,
    plot_energy_waterfall,
    save_editorial_figure,
)


class TestEditorialStyle(unittest.TestCase):
    def test_find_breakeven_x_interpolates_linearly(self):
        xs = [2.0, 3.0, 4.0]
        ys = [-0.5, 0.5, 1.5]
        be = find_breakeven_x(xs, ys, threshold=0.0)
        self.assertIsNotNone(be)
        self.assertAlmostEqual(be, 2.5, places=6)

    def test_find_breakeven_x_returns_none_when_no_crossing(self):
        self.assertIsNone(find_breakeven_x([1.0, 2.0, 3.0], [0.5, 1.0, 1.5], threshold=0.0))

    def test_waterfall_closes_automatically_and_enforces_conservation(self):
        fig, ax = create_editorial_figure(1, 1, figsize=(8.0, 4.5))
        summary = plot_energy_waterfall(
            ax,
            [
                ("Start SoC", 3.60, "total"),
                ("Std Deploy", -2.95, "delta"),
                ("Overtake Extra", -0.39, "delta"),
                ("I²R & Inv Loss", -0.26, "loss"),
                ("T9 Regen", 0.61, "delta"),
            ],
            end_label="End SoC",
        )
        self.assertAlmostEqual(summary["start"], 3.60, places=4)
        self.assertAlmostEqual(summary["end"], 0.61, places=4)
        self.assertAlmostEqual(summary["net_delta"], -2.99, places=4)
        plt.close(fig)

    def test_waterfall_raises_on_conservation_violation(self):
        fig, ax = create_editorial_figure(1, 1, figsize=(8.0, 4.5))
        with self.assertRaises(ValueError):
            plot_energy_waterfall(
                ax,
                [
                    ("Start SoC", 3.60, "total"),
                    ("Deploy", -2.00, "delta"),
                    ("Declared Wrong End", 2.50, "total"),
                ],
                tolerance=0.02,
            )
        plt.close(fig)

    def test_composite_figure_renders_to_png_with_disclaimer(self):
        fig, axes = create_editorial_figure(2, 1, figsize=(10.5, 7.8), height_ratios=[1.1, 1.0])
        add_editorial_header(
            fig,
            kicker="2026 Season Audit / Template Check",
            title="Energy Balance & Break-Even Sensitivity",
            subtitle="Testing reusable editorial module with visual provenance encoding",
        )
        plot_energy_waterfall(
            axes[0],
            [
                ("Start", 3.60, "total"),
                ("Deploy", -3.34, "delta"),
                ("Losses", -0.26, "loss"),
                ("Regen", 0.61, "delta"),
                ("End", 0.61, "total"),
            ],
            title="Energy Conservation Waterfall",
        )
        be = plot_breakeven_curve(
            axes[1],
            x=[3.0, 3.4, 3.8, 4.0],
            y=[-0.45, -0.15, 0.15, 0.30],
            threshold=0.0,
            xlabel="Entry Battery Energy (MJ)",
            ylabel="Margin Before Braking (MJ)",
            x_unit="MJ",
            highlight_points=[(3.60, 0.0, "Assumed Baseline (3.60 MJ)", "assumed")],
            title="Break-Even Entry SoC Sweep",
        )
        self.assertAlmostEqual(be, 3.60, places=6)
        add_provenance_legend(axes[0], kinds=("observed", "model", "assumed"), loc="upper right")
        footer = add_editorial_footer(fig, "Inputs: OpenF1 session conditions, synthetic sweep")
        self.assertIn(SIMULATION_DISCLAIMER, footer)

        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = os.path.join(tmpdir, "editorial_smoke.png")
            saved = save_editorial_figure(fig, out_path, dpi=120)
            self.assertTrue(os.path.isfile(saved))
            self.assertGreater(os.path.getsize(saved), 10_000)

    def test_palette_and_provenance_keys_present(self):
        for key in ("canvas", "panel", "ink", "primary", "baseline", "kicker", "alert", "positive", "warning"):
            self.assertIn(key, EDITORIAL_PALETTE)
        for kind in ("observed", "model", "assumed"):
            self.assertIn(kind, PROVENANCE_STYLES)


if __name__ == "__main__":
    unittest.main()
