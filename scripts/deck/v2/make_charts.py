"""Grafici per la presentazione rifatta (v2).

Tutti i numeri sono copiati dagli output di world_fastfood_classifier.ipynb
(nessun dato nuovo). Esecuzione:
    ~/.venvs/percezione/bin/python make_charts.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).parent / "fig"
OUT.mkdir(exist_ok=True)

# --- Palette condivisa con build_deck_v2.js ---
NAVY = "#111418"
HOT = "#C2185B"    # ipercalorico (>= 600 kcal)
COOL = "#1F77B4"   # non ipercalorico
GREY = "#A3A7AE"
INK = "#1A1D21"
MUTED = "#5F6670"
SRC = {"mcdonalds_us": "#8C8C8C", "multichain_us": "#6A4C93", "tidytuesday_us": "#D19A00"}

plt.rcParams.update({
    "font.family": "Arial",
    "font.size": 11,
    "axes.edgecolor": "#BBBBBB",
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.dpi": 220,
    "savefig.bbox": "tight",
    "savefig.facecolor": "white",
})


def save(fig, name):
    fig.savefig(OUT / name)
    plt.close(fig)
    print("creato", name)


# 1) Quota di ipercalorici con e senza la parola chiave (dumbbell)
flags = [  # (feature, % senza, % con)
    ("is_big\n(double, big, large…)", 13.4, 36.3),
    ("has_bacon", 15.8, 32.8),
    ("is_chicken", 15.2, 24.2),
    ("is_salad", 17.0, 10.6),
    ("is_drink\n(shake, coffee, soda…)", 22.9, 4.1),
]
fig, ax = plt.subplots(figsize=(6.2, 3.6))
for i, (name, without, with_) in enumerate(flags):
    y = len(flags) - 1 - i
    color = HOT if with_ > without else COOL
    ax.plot([without, with_], [y, y], color=color, lw=3, alpha=0.45, zorder=1)
    ax.scatter(without, y, s=70, color=GREY, zorder=2)
    ax.scatter(with_, y, s=90, color=color, zorder=3)
    ax.text(with_, y + 0.28, f"{with_:.0f}%", ha="center", fontsize=10, color=color, fontweight="bold")
    ax.text(without, y - 0.42, f"{without:.0f}%", ha="center", fontsize=9, color=MUTED)
ax.axvline(16.7, color=MUTED, ls=":", lw=1)
ax.text(16.9, len(flags) - 0.45, "media 16,7%", fontsize=9, color=MUTED)
ax.set_yticks(range(len(flags)))
ax.set_yticklabels([f[0] for f in reversed(flags)], fontsize=10)
ax.set_xlim(0, 42)
ax.set_ylim(-0.7, len(flags) - 0.3)
ax.set_xlabel("% di prodotti ≥ 600 kcal   (grigio = parola assente · colore = presente)")
save(fig, "flags.png")

# 2) Mediane per classe: piccoli multipli
medians = [  # (variabile, unità, mediana <600, mediana >=600)
    ("sodio", "mg", 260, 1500),
    ("grassi saturi", "g", 3, 12),
    ("colesterolo", "mg", 25, 90),
    ("fibre", "g", 1, 3),
    ("zuccheri", "g", 6, 9),
    ("grassi trans", "g", 0, 0.5),
]
fig, axes = plt.subplots(2, 3, figsize=(6.4, 3.4))
for ax, (name, unit, low, high) in zip(axes.flat, medians):
    ax.bar([0, 1], [low, high], color=[COOL, HOT], width=0.62)
    for x, v in ((0, low), (1, high)):
        label = f"{v:g}".replace(".", ",")
        ax.text(x, v + high * 0.04, label, ha="center", fontsize=10, fontweight="bold",
                color=COOL if x == 0 else HOT)
    ax.set_title(f"{name} ({unit})", fontsize=10, color=INK)
    ax.set_ylim(0, high * 1.3)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["< 600", "≥ 600"], fontsize=9)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
fig.tight_layout(h_pad=1.2)
save(fig, "medians.png")

# 3) Coefficienti standardizzati (equazione completa senza le altre catene)
coefs = [
    ("sat_fat_g", 2.458), ("sodium_mg", 2.287), ("sugar_g", 1.886), ("fiber_g", 1.532),
    ("is_chicken", 0.819), ("trans_fat_g", 0.593), ("is_salad", -0.317),
    ("Wendy's", -0.568), ("McDonald's", -0.687), ("Chick-fil-A", -0.996),
]
fig, ax = plt.subplots(figsize=(5.6, 3.9))
names = [c[0] for c in coefs][::-1]
vals = [c[1] for c in coefs][::-1]
ax.barh(names, vals, color=[HOT if v > 0 else COOL for v in vals], height=0.62)
for i, v in enumerate(vals):
    ax.text(v + (0.06 if v > 0 else -0.06), i, f"{v:+.2f}".replace(".", ","),
            va="center", ha="left" if v > 0 else "right", fontsize=9.5, color=INK)
ax.axvline(0, color=INK, lw=0.8)
ax.set_xlim(-1.5, 3.0)
ax.set_xlabel("coefficiente (feature standardizzate) · catene rispetto ad Arby's")
save(fig, "coef.png")

# 4) Permutation importance (calo di AUC sul test, 30 ripetizioni)
perm = [
    ("sat_fat_g", 0.113), ("sodium_mg", 0.091), ("fiber_g", 0.034), ("sugar_g", 0.033),
    ("is_chicken", 0.007), ("trans_fat_g", 0.005), ("is_salad", 0.003),
    ("cholesterol_mg", 0.0), ("is_big", 0.0), ("is_drink", 0.0), ("has_bacon", 0.0),
]
fig, ax = plt.subplots(figsize=(5.2, 3.7))
names = [p[0] for p in perm][::-1]
vals = [p[1] for p in perm][::-1]
colors = [HOT if n in ("sat_fat_g", "sodium_mg") else ("#E68AAE" if v >= 0.03 else GREY)
          for n, v in zip(names, vals)]
ax.barh(names, vals, color=colors, height=0.62)
for i, v in enumerate(vals):
    ax.text(v + 0.002, i, f"{v:.3f}".replace(".", ","), va="center", fontsize=9, color=INK)
ax.set_xlim(0, 0.135)
ax.set_xlabel("calo di AUC se mescolo la variabile")
save(fig, "perm.png")

# 5) Curva di apprendimento (tabella della cella 52)
sizes = [84, 193, 302, 411, 520, 629, 738, 847]
auc_train = [1.000, 0.998, 0.993, 0.993, 0.989, 0.989, 0.989, 0.990]
auc_val = [0.951, 0.974, 0.976, 0.980, 0.981, 0.983, 0.985, 0.985]
fig, ax = plt.subplots(figsize=(5.6, 3.3))
ax.plot(sizes, auc_train, "o-", color=GREY, lw=2, label="training")
ax.plot(sizes, auc_val, "o-", color=HOT, lw=2.5, label="validazione (CV 5 fold)")
ax.annotate("+0,004 nella\nseconda metà", xy=(847, 0.985), xytext=(560, 0.958),
            fontsize=10, color=HOT, arrowprops=dict(arrowstyle="->", color=HOT))
ax.set_ylim(0.94, 1.005)
ax.set_xlabel("prodotti usati per l'addestramento")
ax.set_ylabel("AUC")
ax.legend(frameon=False, loc="lower right", fontsize=9)
ax.grid(axis="y", color="#EEEEEE")
save(fig, "learning.png")

# 6) Intervalli di confidenza bootstrap (test set)
cis = [("accuracy", 93.1, 89.8, 95.8), ("recall ipercalorici", 90.9, 82.0, 98.0), ("AUC × 100", 97.8, 96.2, 99.1)]
fig, ax = plt.subplots(figsize=(5.4, 2.4))
for i, (name, est, lo, hi) in enumerate(cis[::-1]):
    ax.plot([lo, hi], [i, i], color=HOT, lw=3, alpha=0.5)
    ax.scatter(est, i, s=80, color=HOT, zorder=3)
    ax.text(hi + 0.4, i, f"{lo:.0f}–{hi:.0f}", va="center", fontsize=9, color=MUTED)
ax.axvline(83.4, color=MUTED, ls=":", lw=1)
ax.text(83.6, 2.35, "baseline 83,4%", fontsize=9, color=MUTED)
ax.set_yticks(range(3))
ax.set_yticklabels([c[0] for c in cis[::-1]])
ax.set_xlim(80, 102)
ax.set_ylim(-0.5, 2.6)
ax.set_xlabel("stima e IC 95% (1000 ricampionamenti del test)")
save(fig, "ci.png")

# 7) Quota di bevande per catena
drinks = [("KFC", 53), ("McDonald's", 52), ("Burger King", 42), ("Wendy's", 36), ("Taco Bell", 34),
          ("Pizza Hut", 0), ("Subway", 0), ("Sonic", 0), ("Arby's", 0), ("Dairy Queen", 0), ("Chick-fil-A", 0)]
src_of = {"KFC": "multichain_us", "McDonald's": "mcdonalds_us", "Burger King": "multichain_us",
          "Wendy's": "multichain_us", "Taco Bell": "multichain_us", "Pizza Hut": "multichain_us",
          "Subway": "tidytuesday_us", "Sonic": "tidytuesday_us", "Arby's": "tidytuesday_us",
          "Dairy Queen": "tidytuesday_us", "Chick-fil-A": "tidytuesday_us"}
fig, ax = plt.subplots(figsize=(5.4, 3.9))
names = [d[0] for d in drinks][::-1]
vals = [d[1] for d in drinks][::-1]
ax.barh(names, vals, color=[SRC[src_of[n]] for n in names], height=0.62)
for i, v in enumerate(vals):
    ax.text(v + 1, i, f"{v}%", va="center", fontsize=9.5, color=INK)
ax.set_xlim(0, 62)
ax.set_xlabel("% di bevande tra i prodotti della catena")
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in SRC.values()]
ax.legend(handles, SRC.keys(), frameon=False, fontsize=9, loc="lower right")
save(fig, "drinks.png")

# 8) Piatti principali: mediana e % >= 600 per catena
mains = [  # (catena, n, mediana kcal, % >= 600, fonte)
    ("Subway", 50, 735, 66, "tidytuesday_us"), ("Sonic", 45, 640, 58, "tidytuesday_us"),
    ("Burger King", 35, 630, 54, "multichain_us"), ("Arby's", 34, 570, 47, "tidytuesday_us"),
    ("Dairy Queen", 18, 525, 39, "tidytuesday_us"), ("McDonald's", 44, 475, 27, "mcdonalds_us"),
    ("Taco Bell", 49, 370, 10, "multichain_us"), ("Wendy's", 25, 370, 20, "multichain_us"),
    ("Chick-fil-A", 25, 350, 12, "tidytuesday_us"), ("KFC", 39, 290, 10, "multichain_us"),
]
fig, ax = plt.subplots(figsize=(6.0, 4.0))
names = [f"{m[0]}  (n={m[1]})" for m in mains][::-1]
vals = [m[2] for m in mains][::-1]
ax.barh(names, vals, color=[SRC[m[4]] for m in mains][::-1], height=0.62)
for i, m in enumerate(mains[::-1]):
    ax.text(m[2] - 12, i, str(m[2]), va="center", ha="right", fontsize=9.5, color="white", fontweight="bold")
    ax.text(1080, i, f"{m[3]}%", va="center", ha="right", fontsize=10,
            color=HOT if m[3] >= 50 else INK, fontweight="bold" if m[3] >= 50 else "normal")
ax.text(1080, 9.75, "% ≥ 600", ha="right", fontsize=9, color=MUTED)
ax.axvline(600, color=INK, ls="--", lw=1)
ax.set_xlim(0, 1090)
ax.set_xticks([0, 200, 400, 600, 800])
ax.set_xlabel("calorie mediane per piatto principale (364 piatti)")
ax.legend(handles, SRC.keys(), frameon=False, fontsize=9, loc="upper center",
          bbox_to_anchor=(0.45, -0.16), ncol=3)
save(fig, "mains.png")

# 9) Le tre fonti
sources = [("mcdonalds_us", 260), ("multichain_us", 791), ("tidytuesday_us", 273)]
fig, ax = plt.subplots(figsize=(4.6, 2.2))
ax.barh([s[0] for s in sources][::-1], [s[1] for s in sources][::-1],
        color=[SRC[s[0]] for s in sources][::-1], height=0.6)
for i, (_, n) in enumerate(sources[::-1]):
    ax.text(n + 12, i, str(n), va="center", fontsize=11, fontweight="bold", color=INK)
ax.set_xlim(0, 900)
ax.set_xlabel("prodotti per fonte")
save(fig, "sources.png")

# 10) Sigmoide con l'esempio calcolato nella cella 62 (z = 0,080 -> P = 0,52)
import numpy as np

z = np.linspace(-6, 6, 300)
fig, ax = plt.subplots(figsize=(4.6, 3.0))
ax.plot(z, 1 / (1 + np.exp(-z)), color=NAVY, lw=2.5)
ax.axhline(0.5, color=MUTED, ls=":", lw=1)
ax.axvline(0, color=MUTED, ls=":", lw=1)
ax.fill_between(z, 0, 1, where=z >= 0, color=HOT, alpha=0.07)
ax.scatter([0.080], [0.52], s=80, color=HOT, zorder=3)
ax.annotate("Crispy Chicken Farmhouse\nSalad (Arby's, 430 kcal)\nz = 0,08 → P = 0,52",
            xy=(0.08, 0.52), xytext=(-5.9, 0.6), fontsize=8.5, color=HOT,
            arrowprops=dict(arrowstyle="->", color=HOT))
ax.text(3.2, 0.12, "P ≥ 0,5\n→ classe 1", fontsize=9, color=HOT, ha="center")
ax.text(-4.3, 0.25, "P < 0,5\n→ classe 0", fontsize=9, color=COOL, ha="center")
ax.set_xlabel("z = somma pesata delle feature")
ax.set_ylabel("P(≥ 600 kcal)")
ax.set_ylim(-0.02, 1.02)
save(fig, "sigmoid.png")
