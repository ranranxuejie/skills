"""Reusable editorial theme and print-clarity helpers for academic paper figures.

Provides a unified Nature/IEEE-style visual system:
- Editorial Slate-Cobalt-Coral-Teal-Amber palette (`THEME`)
- Print-ready rcParams tuned for 175 mm double-column scaling (~0.6x)
- Pixel-offset `panel_tag()` preventing label collisions on narrow subplots
- Zero-shear `display_transform_at()` for rotated glyphs on non-1:1 axes
- Multi-format publication exporter (`pdf`, `eps`, `png`, optional editable `svg`)
"""
import os
import matplotlib.pyplot as plt
import matplotlib.colors as mc
import matplotlib.transforms as mtrans

THEME = {
    "navy": "#0F2942",
    "cobalt": "#1D5B9B",
    "sky": "#6BA3D6",
    "coral": "#C94A38",
    "teal": "#1F8A70",
    "amber": "#D4942A",
    "slate": "#64748B",
    "slate_light": "#94A3B8",
    "text": "#1E293B",
    "text_muted": "#475569",
    "canvas": "#F8FAFC",
    "grid": "#E2E8F0",
    "spine": "#334155",
}


def tint(hex_col, factor=0.5):
    """Mix hex_col toward white by factor in [0, 1]."""
    r, g, b = mc.to_rgb(hex_col)
    return mc.to_hex((r + (1 - r) * factor, g + (1 - g) * factor, b + (1 - b) * factor))


def shade(hex_col, factor=0.25):
    """Darken hex_col toward black by factor in [0, 1]."""
    r, g, b = mc.to_rgb(hex_col)
    return mc.to_hex((r * (1 - factor), g * (1 - factor), b * (1 - factor)))


def apply_editorial_rc():
    """Apply crisp Nature/IEEE typography sized for 175 mm double-column clarity."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "DejaVu Sans"],
        "font.size": 10.0,
        "axes.titlesize": 11.2,
        "axes.labelsize": 10.4,
        "xtick.labelsize": 9.4,
        "ytick.labelsize": 9.4,
        "legend.fontsize": 9.4,
        "axes.edgecolor": THEME["spine"],
        "axes.linewidth": 0.9,
        "axes.labelcolor": THEME["text"],
        "xtick.color": THEME["text_muted"],
        "ytick.color": THEME["text_muted"],
        "xtick.major.width": 0.85,
        "ytick.major.width": 0.85,
        "xtick.major.size": 3.6,
        "ytick.major.size": 3.6,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "mathtext.default": "regular",
    })


def panel_tag(ax, letter, title="", x=0.0, y=1.045, fontsize=11.4, offset_pt=16):
    """Place a bold Nature-style panel tag + pixel-offset subtitle above an axis."""
    ax.text(x, y, letter, transform=ax.transAxes, fontsize=fontsize + 2.0,
            fontweight="bold", color=THEME["navy"], va="bottom", ha="left")
    if title:
        ax.annotate(title, xy=(x, y), xycoords="axes fraction",
                    xytext=(offset_pt, 0.5), textcoords="offset points",
                    fontsize=fontsize, fontweight="bold",
                    color=THEME["navy"], va="bottom", ha="left")


def clean_axes(ax, grid_axis="x"):
    """Remove top/right spines and apply subtle dashed background gridlines."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(THEME["spine"])
    ax.spines["bottom"].set_color(THEME["spine"])
    if grid_axis:
        ax.grid(axis=grid_axis, color=THEME["grid"], linestyle="--",
                linewidth=0.65, alpha=0.85, zorder=0)
        ax.set_axisbelow(True)


def display_transform_at(ax, cx, cy, angle_deg=0.0, dx_pt=0.0, dy_pt=0.0):
    """Zero-shear transform in point units rotated around data anchor (cx, cy)."""
    base = mtrans.Affine2D().scale(1.0 / 72.0).rotate_deg(angle_deg)
    if dx_pt or dy_pt:
        base = base.translate(dx_pt / 72.0, dy_pt / 72.0)
    return base + ax.figure.dpi_scale_trans + mtrans.ScaledTranslation(cx, cy, ax.transData)


def save_publication_figure(fig, stem, formats=("pdf", "eps", "png"), dpi=300, pad_inches=0.06):
    """Save figure into multiple journal/editable formats with tight bounding box."""
    parent = os.path.dirname(os.path.abspath(stem))
    if parent:
        os.makedirs(parent, exist_ok=True)
    paths = []
    for ext in formats:
        out = f"{stem}.{ext}"
        kw = dict(bbox_inches="tight", pad_inches=pad_inches)
        if ext.lower() == "png":
            kw["dpi"] = dpi
        fig.savefig(out, **kw)
        paths.append(out)
    return paths
