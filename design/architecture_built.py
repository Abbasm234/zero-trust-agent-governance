"""Draws design/architecture_built.png, the system as built. Run: python3 design/architecture_built.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

INK, GREY, BLUE, ORANGE = "#222222", "#8A8A8A", "#2F5597", "#C55A11"
fig, ax = plt.subplots(figsize=(13, 7.55))
ax.set_xlim(0, 13)
ax.set_ylim(0.75, 8.3)
ax.axis("off")


def box(cx, cy, w, h, text, face="white", edge=INK, lw=1.2, size=9.5, weight="normal"):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.12",
                                facecolor=face, edgecolor=edge, linewidth=lw, zorder=3))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=size, color=INK,
            fontweight=weight, zorder=4, linespacing=1.25)


def group(x0, y0, x1, y1, title):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                                boxstyle="round,pad=0.02,rounding_size=0.15",
                                facecolor="#FAFAFA", edgecolor=GREY, linewidth=1,
                                linestyle=(0, (5, 4)), zorder=1))
    ax.text(x0 + 0.15, y1 - 0.12, title, ha="left", va="top", fontsize=9.5,
            color="#555555", style="italic", zorder=2)


def arrow(p, q, text="", color=INK, dashed=False, rad=0.0, label_at=0.5, dx=0.0, dy=0.14,
          ha="center", size=8.5):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=13,
                                 linewidth=1.2, color=color,
                                 linestyle=(0, (4, 3)) if dashed else "solid",
                                 connectionstyle=f"arc3,rad={rad}", zorder=2))
    if text:
        x = p[0] + (q[0] - p[0]) * label_at + dx
        y = p[1] + (q[1] - p[1]) * label_at + dy
        ax.text(x, y, text, ha=ha, va="center", fontsize=size, color=color, zorder=5,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.2), linespacing=1.2)


def tag(x, y, letter):
    ax.add_patch(FancyBboxPatch((x - 0.16, y - 0.16), 0.32, 0.32,
                                boxstyle="round,pad=0.02,rounding_size=0.16",
                                facecolor="#FBE5D6", edgecolor=ORANGE, linewidth=1.4, zorder=6))
    ax.text(x, y, letter, ha="center", va="center", fontsize=9, color=ORANGE, fontweight="bold", zorder=7)


# Groups
group(2.2, 6.2, 12.6, 8.2, "Control plane")
group(2.2, 1.0, 5.2, 5.4, "Command interface and system")
group(9.9, 1.0, 12.6, 5.4, "Services (mock)")

# Control plane
box(3.5, 7.1, 2.2, 1.2, "Identity service\nidentity.py\nsigned credential\nfor each role", size=9)
box(6.05, 7.1, 2.4, 1.2, "Capability token service\ntokens.py\nshort lived, narrowed\nwhen delegated", size=9)
box(8.6, 7.1, 2.2, 1.2, "Policy file\ndefault_policy.json\nrules stored as data", size=9)
box(11.2, 7.1, 2.3, 1.2, "Audit log\naudit.py\nhash chained records,\nno payload", size=9)

# Operator, system, gateway, services
box(0.8, 4.6, 1.3, 0.8, "Operator", face="#F2F2F2")
box(3.7, 4.6, 2.5, 0.75, "Command interface\nrun_system.py", size=9)
box(3.7, 3.4, 2.5, 1.0, "System\nsystem.py\none token per role and task", size=9)
box(3.7, 1.95, 2.5, 1.25, "Planner\nworkflows.py\nfixed steps for HR, finance\nand IT helpdesk", size=9)
box(7.9, 4.25, 2.8, 1.9,
    "Runtime gateway\ngateway.py\n\nsix checks in a fixed order,\n"
    "a reason code for each decision,\nany error is a denial",
    face="#DCE6F5", edge=BLUE, lw=2.2, size=9)
box(7.9, 2.3, 2.5, 0.7, "Approval prompt\nanswered by the operator", size=9)
box(11.25, 4.55, 1.9, 0.55, "Email")
box(11.25, 3.7, 1.9, 0.55, "File share")
box(11.25, 2.85, 1.9, 0.55, "Tickets")
box(11.25, 2.0, 1.9, 0.55, "SQLite database")

# Flows
arrow((1.47, 4.6), (2.43, 4.6), "1 request", dx=-0.12, dy=0.24)
arrow((3.7, 4.22), (3.7, 3.92))
arrow((3.7, 2.9), (3.7, 2.6), "2 plan", dx=0.2, dy=0.0, ha="left")
arrow((2.9, 5.4), (2.9, 6.48), "3 authenticate", dx=-0.1, dy=0.0, ha="right")
arrow((4.4, 5.4), (5.5, 6.48), "4 task tokens", dx=-0.85, dy=0.0)
arrow((5.2, 4.55), (6.48, 4.55), "5 step + token", dy=0.22)
arrow((6.48, 3.95), (5.2, 3.95), "decision,\nreason code", dy=-0.3)
arrow((7.2, 5.2), (6.2, 6.48), "6 verify token", dx=0.78, dy=0.02)
arrow((8.0, 5.2), (8.7, 6.48), "7 rules", dx=0.45, dy=0.02)
arrow((8.9, 5.2), (10.9, 6.48), "9 record decision", label_at=0.45, dx=0.95, dy=0.0)
arrow((7.9, 3.28), (7.9, 2.67), "8 ask before an\nexternal share", dx=0.14, dy=0.0, ha="left")
arrow((5.2, 1.55), (9.9, 1.55), "10 allowed step", dy=0.19, label_at=0.3)
arrow((9.9, 1.2), (5.2, 1.2), "11 labelled result", dy=-0.19, label_at=0.7)

# Where the three attackers of the threat model enter
tag(12.33, 5.12, "A")
tag(6.32, 5.36, "B")
tag(12.3, 7.78, "C")

out = Path(__file__).with_name("architecture_built.png")
fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
print("wrote", out)
