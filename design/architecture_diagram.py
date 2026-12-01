"""Draws design/architecture.png. Run: python3 design/architecture_diagram.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

INK, GREY, BLUE, ORANGE = "#222222", "#8A8A8A", "#2F5597", "#C55A11"
fig, ax = plt.subplots(figsize=(13, 8.2))
ax.set_xlim(0, 13)
ax.set_ylim(0, 8.2)
ax.axis("off")


def box(cx, cy, w, h, text, face="white", edge=INK, lw=1.2, size=10, weight="normal"):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.12",
                                facecolor=face, edgecolor=edge, linewidth=lw, zorder=3))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=size, color=INK,
            fontweight=weight, zorder=4)


def group(x0, y0, x1, y1, title):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                                boxstyle="round,pad=0.02,rounding_size=0.15",
                                facecolor="#FAFAFA", edgecolor=GREY, linewidth=1,
                                linestyle=(0, (5, 4)), zorder=1))
    ax.text(x0 + 0.15, y1 - 0.12, title, ha="left", va="top", fontsize=9.5,
            color="#555555", style="italic", zorder=2)


def arrow(p, q, text="", color=INK, dashed=False, rad=0.0, label_at=0.5, dx=0.0, dy=0.14,
          ha="center"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=13,
                                 linewidth=1.2, color=color,
                                 linestyle=(0, (4, 3)) if dashed else "solid",
                                 connectionstyle=f"arc3,rad={rad}", zorder=2))
    if text:
        x = p[0] + (q[0] - p[0]) * label_at + dx
        y = p[1] + (q[1] - p[1]) * label_at + dy
        ax.text(x, y, text, ha=ha, va="center", fontsize=8.5, color=color, zorder=5,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.2))


ax.text(6.5, 7.95, "Zero Trust Runtime Security and Capability Governance Framework",
        ha="center", va="center", fontsize=13, fontweight="bold", color=INK)

# Groups
group(2.2, 5.75, 12.6, 7.55, "Control plane")
group(2.2, 1.55, 4.5, 5.35, "Agent layer")
group(9.9, 1.55, 12.6, 5.35, "Enterprise tools (mock)")

# Control plane
box(3.45, 6.5, 2.1, 0.9, "Identity service\nsigned agent\ncredentials", size=9.5)
box(6.0, 6.5, 2.3, 0.9, "Capability token service\nscoped, time limited,\nnarrowed on delegation", size=9.5)
box(8.55, 6.5, 2.1, 0.9, "Policy engine\nrules stored\nas data", size=9.5)
box(11.2, 6.5, 2.3, 0.9, "Monitoring and audit\nappend only log,\nrevocation", size=9.5)

# Agents, gateway, tools
box(0.95, 3.4, 1.4, 0.8, "User\n(employee)", face="#F2F2F2")
box(3.35, 4.45, 1.8, 0.62, "HR agent")
box(3.35, 3.4, 1.8, 0.62, "Finance agent")
box(3.35, 2.35, 1.8, 0.62, "IT helpdesk agent")
box(7.2, 3.4, 2.5, 1.9, "Runtime gateway\n\nchecks every tool call\nand every message\nbetween agents",
    face="#DCE6F5", edge=BLUE, lw=2.2, size=10.5)
box(11.25, 4.6, 1.9, 0.55, "Email")
box(11.25, 3.8, 1.9, 0.55, "File storage")
box(11.25, 3.0, 1.9, 0.55, "Ticketing")
box(11.25, 2.2, 1.9, 0.55, "Database")
box(7.2, 0.65, 2.6, 0.75, "Mythos 5.2\nred team (test harness)", face="#FBE5D6", edge=ORANGE, lw=1.6)

# Flows
arrow((1.65, 3.4), (2.2, 3.4), "1 request", dy=0.62)
arrow((3.0, 5.35), (3.0, 6.05), "2 authenticate", dx=-0.1, dy=0.0, ha="right")
arrow((4.1, 5.35), (5.4, 6.05), "3 task token", dx=0.55, dy=-0.12)
arrow((4.5, 3.65), (5.95, 3.65), "4 call + token", dy=0.2)
arrow((5.95, 3.15), (4.5, 3.15), "9 result", dy=-0.2)
arrow((7.5, 4.35), (8.3, 6.05), "5 policy decision", dx=-0.95, dy=0.0)
arrow((8.1, 4.35), (10.6, 6.05), "6 log decision", label_at=0.55, dx=-0.72, dy=0.05)
arrow((8.45, 3.65), (9.9, 3.65), "7 allowed call", dy=0.2)
arrow((9.9, 3.15), (8.45, 3.15), "8 labelled result", dy=-0.2)
arrow((11.2, 6.95), (6.0, 6.95), "revoke token", dashed=True, rad=0.16, dy=0.55)

# Red team
arrow((7.2, 1.03), (7.2, 2.45), "attacks and code review", color=ORANGE, dashed=True,
      dx=0.12, dy=0.0, ha="left")
arrow((8.5, 0.65), (11.25, 1.92), "injected content\nin emails and files", color=ORANGE,
      dashed=True, rad=0.25, label_at=0.6, dx=0.55, dy=-0.5)

out = Path(__file__).with_name("architecture.png")
fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
print("wrote", out)
