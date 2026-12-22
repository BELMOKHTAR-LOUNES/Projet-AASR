#!/usr/bin/env python3
"""Genere la presentation de soutenance (16:9, editable, notes de presentateur).

Toutes les donnees sont lues dans results/tables/ ; les figures reutilisees
proviennent de results/figures/. Aucun chiffre n'est invente.

Usage :
    py slides/build_presentation.py
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "results" / "tables"
FIGURES = ROOT / "results" / "figures"
OUT = ROOT / "slides" / "presentation_soutenance_anomalies_zero_day.pptx"

FONT = "Segoe UI"
NAVY = "0B1F3A"
BLUE = "1F6FEB"
ALERT = "D64545"       # attaques, faux positifs, points critiques
ORANGE = "F28C28"      # autoencodeur
INK = "1B2A3D"
MUTED = "5B6B80"
LIGHT = "F4F7FB"
LINE = "D8E1EC"
WHITE = "FFFFFF"

MODEL_NAMES = {
    "isolation_forest": "Isolation Forest",
    "one_class_svm": "One-Class SVM",
    "lof": "LOF",
    "autoencoder": "Autoencodeur",
    "kmeans": "K-means",
}
MODEL_ORDER = ["isolation_forest", "one_class_svm", "lof", "autoencoder", "kmeans"]
MODEL_COLORS = {
    "isolation_forest": "1F6FEB",  # bleu
    "one_class_svm": "7B4FD1",     # violet
    "lof": "1E9E6A",               # vert
    "autoencoder": "F28C28",       # orange
    "kmeans": "7A8796",            # gris
}


def rgb(hexstr: str) -> RGBColor:
    return RGBColor.from_string(hexstr)


def fmt(v: float, digits: int = 3) -> str:
    return f"{v:.{digits}f}".replace(".", ",")


# ---------------------------------------------------------------------------
# Lecture des donnees reelles
# ---------------------------------------------------------------------------

def load_data() -> dict:
    s1 = pd.read_csv(TABLES / "s1_metrics.csv")
    s1 = s1[s1["threshold_name"] == "p99"].set_index("model")
    s2 = pd.read_csv(TABLES / "s2_family_metrics.csv")
    s2 = s2[s2["threshold_name"] == "p99"]
    s3 = pd.read_csv(TABLES / "s3_pollution.csv")
    cv = pd.read_csv(TABLES / "cv_summary.csv").set_index("model")
    drift = pd.read_csv(TABLES / "s1_threshold_drift.csv")
    drift = drift[drift["threshold_name"] == "p99"].set_index("model")
    prev = pd.read_csv(TABLES / "prevalence_sweep.csv")
    abl = pd.read_csv(TABLES / "sanity_ablation.csv")
    tfree = pd.read_csv(TABLES / "s1_threshold_free_metrics.csv")
    return {
        "s1": s1, "s2": s2, "s3": s3, "cv": cv, "drift": drift,
        "prev": prev, "abl": abl, "tfree": tfree,
        "audit_clean": json.loads((TABLES / "audit_nettoyage.json").read_text(encoding="utf-8")),
        "audit_split": json.loads((TABLES / "audit_decoupage.json").read_text(encoding="utf-8")),
        "feat": json.loads((TABLES / "feature_selection_report.json").read_text(encoding="utf-8")),
        "hyper": json.loads((TABLES / "best_hyperparameters.json").read_text(encoding="utf-8")),
        "meta": json.loads((TABLES / "run_metadata.json").read_text(encoding="utf-8")),
        "sanity_flags": (TABLES / "sanity_flags.csv").read_text(encoding="utf-8").strip(),
    }


# ---------------------------------------------------------------------------
# Graphiques matplotlib (style coherent avec le theme, a partir des CSV)
# ---------------------------------------------------------------------------

def _style_mpl():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "DejaVu Sans"],
        "axes.edgecolor": LINE,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "axes.titlesize": 14,
        "axes.labelsize": 12,
        "xtick.labelsize": 11,
        "ytick.labelsize": 11,
        "legend.fontsize": 11,
        "figure.facecolor": WHITE,
        "axes.facecolor": WHITE,
    })


def chart_metrics(d: dict, path: Path) -> None:
    """F1 et PR-AUC par modele (S1, p99)."""
    _style_mpl()
    fig, ax = plt.subplots(figsize=(7.2, 3.1), dpi=180)
    x = np.arange(len(MODEL_ORDER))
    labels = [MODEL_NAMES[m] for m in MODEL_ORDER]
    f1 = [d["s1"].loc[m, "f1"] for m in MODEL_ORDER]
    pr = [d["s1"].loc[m, "pr_auc"] for m in MODEL_ORDER]
    bars = ax.bar(x - 0.19, f1, 0.36, label="F1", color="#" + BLUE)
    bars2 = ax.bar(x + 0.19, pr, 0.36, label="PR-AUC", color="#" + NAVY)
    for b in list(bars) + list(bars2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.015,
                f"{b.get_height():.3f}", ha="center", va="bottom", fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=12, ha="right")
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("Score")
    ax.set_title("F1 et PR-AUC par détecteur — seuil p99")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False, loc="upper right")
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def chart_family_heatmap(d: dict, path: Path) -> None:
    """Heatmap rappel famille x modele (S2, p99)."""
    _style_mpl()
    pivot = d["s2"].pivot(index="family", columns="model", values="recall")
    pivot = pivot.reindex(columns=MODEL_ORDER)
    fig, ax = plt.subplots(figsize=(7.8, 4.6), dpi=180)
    im = ax.imshow(pivot.to_numpy(), cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(MODEL_ORDER)))
    ax.set_xticklabels([MODEL_NAMES[m] for m in MODEL_ORDER], rotation=18, ha="right",
                       fontsize=11, fontweight="bold")
    for j, m in enumerate(MODEL_ORDER):
        ax.get_xticklabels()[j].set_color("#" + MODEL_COLORS[m])
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(pivot.index, fontsize=11)
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            v = pivot.iloc[i, j]
            ax.text(j, i, f"{v:.2f}".replace(".", ","), ha="center", va="center",
                    fontsize=11, fontweight="bold",
                    color="#" + (WHITE if v < 0.2 or v > 0.8 else INK))
    cb = fig.colorbar(im, ax=ax, shrink=0.82, pad=0.02)
    cb.set_label("Rappel (zero-day)", fontsize=11)
    ax.set_title("Rappel par famille jamais vue (S2, seuil p99)", fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def chart_pollution(d: dict, path: Path) -> None:
    """Rappel vs taux de pollution (S3, seuil p99 propre)."""
    _style_mpl()
    fig, ax = plt.subplots(figsize=(6.2, 3.4), dpi=180)
    for m in MODEL_ORDER:
        g = d["s3"][d["s3"]["model"] == m].sort_values("pollution_pct")
        ax.plot(g["pollution_pct"], g["recall"], marker="o", lw=2.4, ms=7,
                color="#" + MODEL_COLORS[m], label=MODEL_NAMES[m])
    ax.set_xlabel("Attaques injectées dans le train (%)")
    ax.set_ylabel("Rappel sur le test")
    ax.set_title("Dégradation sous pollution (seuil p99 propre)")
    ax.set_xticks([0, 1, 5, 10])
    ax.set_xticklabels(["0 %", "1 %", "5 %", "10 %"])
    ax.set_ylim(0, 0.27)
    ax.grid(alpha=0.3)
    ax.legend(frameon=False, fontsize=10, loc="upper right")
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Helpers PowerPoint
# ---------------------------------------------------------------------------

class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)
        self.n = 0

    def slide(self, title: str = "", source: str = "", dark: bool = False):
        self.n += 1
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb(NAVY if dark else WHITE)
        if not dark:
            # mince bandeau bleu en haut
            bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0),
                                     Inches(13.333), Inches(0.09))
            bar.fill.solid()
            bar.fill.fore_color.rgb = rgb(BLUE)
            bar.line.fill.background()
            if title:
                self.text(s, 0.55, 0.28, 11.4, 0.62, title, 30, bold=True, color=NAVY)
                line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(0.98),
                                          Inches(12.23), Inches(0.018))
                line.fill.solid()
                line.fill.fore_color.rgb = rgb(LINE)
                line.line.fill.background()
        # pied de page : source a gauche, numero a droite
        self.text(s, 0.55, 7.06, 10.4, 0.3, source, 12, color=MUTED if not dark else "AFC3DC")
        self.text(s, 11.8, 7.06, 0.98, 0.3, f"{self.n:02d} / 19", 12,
                  bold=True, color=MUTED if not dark else "AFC3DC", align=PP_ALIGN.RIGHT)
        return s

    def text(self, s, x, y, w, h, content, size=18, bold=False, color=INK,
             align=PP_ALIGN.LEFT, italic=False, valign=MSO_ANCHOR.TOP):
        box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.02)
        tf.margin_top = tf.margin_bottom = Inches(0.01)
        tf.vertical_anchor = valign
        lines = content.split("\n")
        for i, ln in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            p.space_after = Pt(3)
            r = p.add_run()
            r.text = ln
            r.font.name = FONT
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.italic = italic
            r.font.color.rgb = rgb(color)
        return box

    def bullets(self, s, x, y, w, h, items, size=18, color=INK, gap=8):
        box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.02)
        for i, it in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_after = Pt(gap)
            r = p.add_run()
            r.text = "▪  " + it
            r.font.name = FONT
            r.font.size = Pt(size)
            r.font.color.rgb = rgb(color)
        return box

    def card(self, s, x, y, w, h, title="", body="", accent=BLUE,
             bg=LIGHT, title_size=16, body_size=14):
        sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y),
                                Inches(w), Inches(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(bg)
        sh.line.color.rgb = rgb(LINE)
        sh.line.width = Pt(0.8)
        # liseré d'accent a gauche
        strip = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y),
                                   Inches(0.07), Inches(h))
        strip.fill.solid()
        strip.fill.fore_color.rgb = rgb(accent)
        strip.line.fill.background()
        if title:
            self.text(s, x + 0.2, y + 0.12, w - 0.32, 0.36, title,
                      title_size, bold=True, color=NAVY)
        if body:
            self.text(s, x + 0.2, y + 0.52, w - 0.32, h - 0.6, body,
                      body_size, color=INK)
        return sh

    def takeaway(self, s, text, y=6.42, accent=BLUE):
        sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(y),
                                Inches(12.23), Inches(0.52))
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(LIGHT)
        sh.line.fill.background()
        strip = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(y),
                                   Inches(0.07), Inches(0.52))
        strip.fill.solid()
        strip.fill.fore_color.rgb = rgb(accent)
        strip.line.fill.background()
        self.text(s, 0.75, y + 0.1, 11.85, 0.34, "Ce qu'il faut retenir : " + text,
                  14, bold=True, color=NAVY)

    def image_fit(self, s, path: Path, x, y, w, h):
        from PIL import Image
        with Image.open(path) as im:
            iw, ih = im.size
        scale = min(w / iw, h / ih)
        ww, hh = iw * scale, ih * scale
        s.shapes.add_picture(str(path), Inches(x + (w - ww) / 2),
                             Inches(y + (h - hh) / 2),
                             width=Inches(ww), height=Inches(hh))

    def table(self, s, x, y, w, h, headers, rows, col_widths=None,
              font_size=13, header_size=13, highlight=None):
        """Tableau editable. highlight = set de (row_idx, col_idx)."""
        highlight = highlight or set()
        shape = s.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y),
                                   Inches(w), Inches(h))
        tbl = shape.table
        if col_widths:
            for j, cw in enumerate(col_widths):
                tbl.columns[j].width = Inches(cw)
        for j, htxt in enumerate(headers):
            cell = tbl.cell(0, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(NAVY)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.06)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = htxt
            r.font.name = FONT
            r.font.size = Pt(header_size)
            r.font.bold = True
            r.font.color.rgb = rgb(WHITE)
        for i, row in enumerate(rows, start=1):
            for j, val in enumerate(row):
                cell = tbl.cell(i, j)
                cell.fill.solid()
                if (i - 1, j) in highlight:
                    cell.fill.fore_color.rgb = rgb("E7F0FF")
                else:
                    cell.fill.fore_color.rgb = rgb(WHITE if i % 2 else LIGHT)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.margin_left = cell.margin_right = Inches(0.06)
                p = cell.text_frame.paragraphs[0]
                p.alignment = PP_ALIGN.CENTER if j > 0 else PP_ALIGN.LEFT
                r = p.add_run()
                r.text = str(val)
                r.font.name = FONT
                r.font.size = Pt(font_size)
                r.font.bold = (i - 1, j) in highlight
                r.font.color.rgb = rgb(NAVY if (i - 1, j) in highlight else INK)
        return shape

    def arrow(self, s, x, y, w=0.38, h=0.28, color=BLUE):
        sh = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y),
                                Inches(w), Inches(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(color)
        sh.line.fill.background()
        return sh

    def notes(self, s, text):
        s.notes_slide.notes_text_frame.text = text.strip()


# ---------------------------------------------------------------------------
# Construction des diapositives
# ---------------------------------------------------------------------------

def build():
    d = load_data()
    s1 = d["s1"]
    clean, split, feat, meta = d["audit_clean"], d["audit_split"], d["feat"], d["meta"]
    deck = Deck()
    P = deck.prs

    with tempfile.TemporaryDirectory(prefix="aasr_slides_") as tmp:
        tmp = Path(tmp)
        chart_metrics(d, tmp / "metrics.png")
        chart_family_heatmap(d, tmp / "heatmap.png")
        chart_pollution(d, tmp / "pollution.png")

        # ---------------- 1. Titre (fond sombre) ----------------
        s = deck.slide(dark=True)
        bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0),
                                 Inches(0.18), Inches(7.5))
        bar.fill.solid(); bar.fill.fore_color.rgb = rgb(BLUE); bar.line.fill.background()
        deck.text(s, 0.9, 0.65, 11.5, 0.4,
                  "UNIVERSITÉ A. MIRA DE BÉJAÏA · FACULTÉ DES SCIENCES EXACTES", 14,
                  bold=True, color="9CB8DC")
        deck.text(s, 0.9, 1.12, 11.5, 0.4,
                  "Master 1 — Architecture et Administration des Systèmes et Réseaux (AASR)",
                  15, color="C7D8EC")
        deck.text(s, 0.9, 1.95, 11.5, 1.4,
                  "Détection d'anomalies non supervisée", 36, bold=True, color=WHITE)
        deck.text(s, 0.9, 2.85, 11.5, 0.65,
                  "Attaques zero-day sur trafic réseau — UNSW-NB15 (sujet 2)", 22,
                  color="78B4FF")
        ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(3.7),
                                Inches(4.6), Inches(0.035))
        ln.fill.solid(); ln.fill.fore_color.rgb = rgb(BLUE); ln.line.fill.background()
        deck.text(s, 0.9, 4.25, 11.4, 1.0,
                  "Réalisé par : BELMOKHTAR Lounes · BEN CHERIF Amine\n"
                  "Encadré par : Dr. CHERIFI", 18, color=WHITE)
        deck.text(s, 0.9, 5.55, 11.4, 0.8,
                  "Année universitaire 2026-2027 · Soutenance de projet de fin de cycle",
                  16, color="9CB8DC")
        deck.text(s, 0.9, 7.06, 10.4, 0.3,
                  "Tous les résultats proviennent d'une exécution réelle (graine 42)", 12,
                  color="AFC3DC")
        deck.notes(s, """
Bonjour, nous présentons notre projet de fin de cycle de Master 1 AASR, encadré par Dr. CHERIFI.
Le sujet porte sur la détection d'anomalies non supervisée appliquée aux attaques zero-day sur le jeu UNSW-NB15.
L'idée centrale est d'entraîner cinq détecteurs uniquement sur du trafic normal, puis de mesurer leur capacité à repérer des attaques jamais vues.
Tous les chiffres que nous allons montrer proviennent d'une exécution réelle et reproductible, avec une graine fixée à 42.
Nous commençons par le contexte et la problématique.
""")

        # ---------------- 2. Problématique ----------------
        s = deck.slide("Pourquoi la détection par anomalie ?",
                       "Source : cours AASR ; Moustafa & Slay (2015), UNSW-NB15")
        deck.card(s, 0.55, 1.28, 5.75, 2.45, "IDS à signatures",
                  "• Base de règles : attaques déjà connues\n"
                  "• Délai entre l'apparition d'une attaque et sa signature\n"
                  "• Une attaque inédite ne déclenche aucune alerte",
                  accent=ALERT, title_size=19, body_size=16)
        deck.card(s, 6.98, 1.28, 5.8, 2.45, "IDS par anomalie",
                  "• Apprentissage du trafic normal uniquement\n"
                  "• Un écart fort au normal déclenche une alerte\n"
                  "• Aucune étiquette d'attaque nécessaire à l'entraînement",
                  accent=BLUE, title_size=19, body_size=16)
        # schema simple
        deck.text(s, 0.55, 4.0, 12.2, 0.35, "Schéma comparatif", 15, bold=True, color=NAVY)
        deck.card(s, 0.55, 4.45, 2.2, 0.85, "Flux réseau", "", accent=NAVY, bg=WHITE,
                  title_size=16)
        deck.arrow(s, 2.9, 4.73)
        deck.card(s, 3.42, 4.45, 3.6, 0.85, "Règle connue ?", "Signature : oui / non",
                  accent=ALERT, title_size=16, body_size=13)
        deck.arrow(s, 7.16, 4.73)
        deck.card(s, 7.68, 4.45, 2.2, 0.85, "Attaque", "inédite → ratée",
                  accent=ALERT, title_size=16, body_size=13)
        deck.card(s, 10.05, 4.45, 2.73, 0.85, "Modèle du normal", "écart → alerte",
                  accent=BLUE, title_size=16, body_size=13)
        deck.text(s, 0.55, 5.55, 12.2, 0.65,
                  "Question de recherche : peut-on détecter une attaque jamais vue sans l'avoir vue à l'entraînement ?",
                  18, bold=True, color=NAVY)
        deck.takeaway(s, "On apprend la forme du normal ; le prix à payer est le taux de fausses alertes.",
                      accent=ALERT)
        deck.notes(s, """
Un IDS à signatures est efficace contre les attaques déjà cataloguées, mais il laisse un intervalle de vulnérabilité avant qu'une nouvelle règle soit écrite.
Notre hypothèse est qu'un modèle entraîné uniquement sur du trafic légitime peut signaler un comportement inédit comme anomalie.
Cela évite d'avoir besoin d'étiquettes d'attaques pour l'apprentissage, mais déplace le problème vers le choix du seuil et le coût des fausses alertes.
La diapositive suivante fixe les objectifs et le plan de l'exposé.
""")

        # ---------------- 3. Objectifs et plan ----------------
        s = deck.slide("Objectifs et plan de la présentation",
                       "Source : cahier des charges AASR, sujet 2")
        deck.text(s, 0.55, 1.25, 5.7, 0.4, "Objectifs", 20, bold=True, color=NAVY)
        deck.bullets(s, 0.55, 1.78, 5.8, 3.6, [
            "Comparer cinq détecteurs non supervisés",
            "Construire un protocole sans fuite de données",
            "Évaluer zero-day, seuils et pollution",
            "Vérifier chaque score avant de le présenter",
            "Proposer une architecture de déploiement",
        ], size=18, gap=14)
        deck.text(s, 6.75, 1.25, 6.0, 0.4, "Plan", 20, bold=True, color=NAVY)
        for i, (t, sub) in enumerate([
            ("01  Données & protocole", "UNSW-NB15, anti-fuite, S1/S2/S3"),
            ("02  Méthodes & seuils", "5 détecteurs, stratégies de seuil"),
            ("03  Résultats & audits", "métriques, zero-day, pollution"),
            ("04  Déploiement & limites", "architecture, vérification"),
        ]):
            deck.card(s, 6.75, 1.78 + i * 1.05, 6.03, 0.9, t, sub, accent=BLUE,
                      title_size=16, body_size=13)
        deck.takeaway(s, "La rigueur du protocole prime sur la recherche d'un score élevé.")
        deck.notes(s, """
Nos objectifs sont de comparer cinq méthodes non supervisées sur un protocole rigoureux, puis d'analyser leurs limites opérationnelles.
Le plan suit le fil logique : les données et le découpage, les méthodes et le seuil, les résultats avec leur vérification, enfin le déploiement.
Nous insistons sur la règle du cours : un score proche de 100 % doit être expliqué et vérifié, jamais présenté tel quel.
Passons maintenant au jeu de données.
""")

        # ---------------- 4. Dataset et exploration ----------------
        s = deck.slide("UNSW-NB15 : un trafic très déséquilibré",
                       "Source : results/tables/audit_nettoyage.json ; results/figures/01_classes.png")
        deck.image_fit(s, FIGURES / "01_classes.png", 0.55, 1.22, 7.5, 4.95)
        deck.card(s, 8.25, 1.22, 4.53, 1.45, "Nettoyage réel",
                  "257 673 lignes brutes → 162 745\n94 928 doublons retirés · identifiant supprimé",
                  accent=BLUE, title_size=16, body_size=14)
        deck.card(s, 8.25, 2.82, 4.53, 1.45, "Classes",
                  "85 722 flux normaux · 77 023 attaques\n9 familles d'attaques",
                  accent=ALERT, title_size=16, body_size=14)
        deck.card(s, 8.25, 4.42, 4.53, 1.75, "Observations clés",
                  "Exploits : 27 434 · Fuzzers : 20 960\nWorms : 171 (famille quasi absente)\nVariables : 60 → 51 après sélection",
                  accent=BLUE, title_size=16, body_size=14)
        deck.takeaway(s, "Le déséquilibre et la rareté de certaines familles dominent l'évaluation.",
                      accent=ALERT)
        deck.notes(s, """
Nous retenons UNSW-NB15 plutôt que CIC-IDS2017 : les fichiers sont légers et l'étiquetage par famille est plus exploitable.
Les deux CSV officiels totalisent 257 673 lignes ; après suppression de l'identifiant et de 94 928 doublons, il reste 162 745 flux.
On compte 85 722 flux normaux et 77 023 attaques réparties en neuf familles, avec des écarts énormes : 27 434 Exploits contre seulement 171 Worms.
Ce déséquilibre explique pourquoi la précision seule est trompeuse et pourquoi nous utilisons aussi le rappel et la PR-AUC.
La diapositive suivante décrit le prétraitement.
""")

        # ---------------- 5. Prétraitement et sélection ----------------
        s = deck.slide("Prétraitement et sélection sans fuite",
                       "Source : results/tables/feature_selection_report.json ; src/preprocessing.py")
        steps = [
            ("1. Fusion", "2 CSV UNSW-NB15"),
            ("2. Nettoyage", "id · doublons"),
            ("3. Transformation", "log1p · robust scaling"),
            ("4. Encodage", "rare → _RARE_ · one-hot"),
            ("5. Sélection", "variance · corrélation"),
        ]
        for i, (t, sub) in enumerate(steps):
            x = 0.55 + i * 2.5
            deck.card(s, x, 1.32, 2.2, 1.35, t, sub, accent=BLUE,
                      title_size=15, body_size=13)
            if i < 4:
                deck.arrow(s, x + 2.24, 1.84, 0.24, 0.24)
        deck.card(s, 0.55, 3.0, 5.95, 2.85, "Règle anti-fuite",
                  "Scaler, encodeur et sélection sont ajustés\n"
                  "uniquement sur le trafic normal d'entraînement.\n"
                  "Aucune étiquette d'attaque n'intervient dans\n"
                  "la sélection des variables.",
                  accent=BLUE, title_size=18, body_size=15)
        deck.card(s, 6.83, 3.0, 5.95, 2.85, "Gain et déséquilibre",
                  "60 → 58 (variance) → 51 variables\n"
                  "7 variables redondantes retirées (corrélation > 0,95)\n"
                  "Pas de sur-échantillonnage : les métriques\n"
                  "sont centrées sur la classe minoritaire.",
                  accent=ALERT, title_size=18, body_size=15)
        deck.takeaway(s, "Toute transformation est apprise sur le normal seul, jamais sur le test.")
        deck.notes(s, """
Le pipeline suit cinq étapes : fusion des deux CSV, nettoyage, transformation logarithmique et centrage-réduction robuste, encodage des catégories, puis sélection de variables.
Le point critique est la règle anti-fuite : le scaler, l'encodeur et la sélection ne voient que le trafic normal d'entraînement.
La sélection réduit le nombre de variables de 60 à 51 en retirant les colonnes constantes et sept variables trop corrélées, sans jamais regarder l'étiquette d'attaque.
Nous n'avons pas sur-échantillonné la classe minoritaire afin de conserver une évaluation réaliste du taux de fausses alertes.
Voyons maintenant le découpage expérimental.
""")

        # ---------------- 6. Protocole expérimental ----------------
        s = deck.slide("Protocole zero-day : découpage sans recouvrement",
                       "Source : results/tables/audit_decoupage.json (graine 42, hash_overlaps = {})")
        deck.text(s, 0.55, 1.2, 12.2, 0.35, "Trafic normal (85 722 flux disponibles)",
                  16, bold=True, color=NAVY)
        for i, (t, sub, w) in enumerate([
            ("Train normal", "20 000 · 60 %", 4.0),
            ("Validation normale", "5 000 · 20 %", 4.0),
            ("Test normal", "10 000 · 20 %", 3.8),
        ]):
            x = 0.55 + sum([4.15, 4.15, 0][:i])
            deck.card(s, x, 1.6, w, 0.95, t, sub, accent=BLUE, title_size=16, body_size=14)
        deck.text(s, 0.55, 2.75, 12.2, 0.35, "Attaques par famille (77 023 flux)",
                  16, bold=True, color=ALERT)
        for i, (t, sub, w) in enumerate([
            ("Réglage", "5 863 · 10 %", 3.8),
            ("Test attaques", "29 177 · 60 %", 4.0),
            ("Pollution", "23 107 · 30 %", 3.9),
        ]):
            x = 0.55 + sum([3.95, 4.15, 0][:i])
            deck.card(s, x, 3.15, w, 0.95, t, sub, accent=ALERT, title_size=16, body_size=14)
        for i, (t, sub) in enumerate([
            ("S1 · Baseline", "normal → normal + toutes attaques"),
            ("S2 · Zero-day", "1 famille cachée du train ET du réglage"),
            ("S3 · Pollution", "0 / 1 / 5 / 10 % d'attaques, seuil figé"),
        ]):
            deck.card(s, 0.55 + i * 4.13, 4.4, 3.95, 1.6, t, sub,
                      accent=BLUE if i < 2 else ALERT, title_size=16, body_size=14)
        deck.takeaway(s, "Audit par hachage : 0 recouvrement ; le seuil est calibré hors du test.",
                      accent=BLUE)
        deck.notes(s, """
Cette diapositive est la preuve de rigueur du travail. Les deux CSV officiels ont un découpage inversé : nous les fusionnons puis refaisons notre propre partition.
Le trafic normal est séparé en 60 % train, 20 % validation et 20 % test. Les attaques sont réparties famille par famille en 10 % pour le réglage, 60 % pour le test et 30 % pour la pollution.
Le scénario S2 retire complètement une famille du train et du réglage du seuil, ce qui simule réellement une attaque jamais vue.
L'audit par hachage confirme zéro recouvrement entre les jeux, et le seuil p99 est fixé sur la validation normale.
Nous passons aux cinq algorithmes comparés.
""")

        # ---------------- 7. Les 5 méthodes ----------------
        s = deck.slide("Cinq façons de mesurer « c'est bizarre »",
                       "Source : src/models.py ; results/tables/best_hyperparameters.json")
        rows = [
            ["Isolation Forest", "Coupures aléatoires", "−score_samples", "200 arbres", "Rapide", "Rappel faible"],
            ["One-Class SVM", "Marge autour du normal", "−decision_function", "nu = 0,05 ; γ = 0,05", "Robuste au bruit", "Ajustement lent"],
            ["LOF", "Densité locale", "Facteur d'anomalie", "50 voisins", "Meilleure PR-AUC", "Sensible à la densité"],
            ["Autoencodeur", "Reconstruction", "Erreur MSE", "51→64→32→16… · 40 époques", "Meilleur F1", "Coût d'entraînement"],
            ["K-means", "Distance aux centres", "Distance normalisée", "k = 4", "Très rapide", "Rappel très faible"],
        ]
        deck.table(s, 0.55, 1.3, 12.23, 4.7,
                   ["Modèle", "Principe", "Score d'anomalie", "Réglage clé", "Point fort", "Point faible"],
                   rows, col_widths=[1.95, 2.2, 2.15, 2.6, 1.7, 1.63],
                   font_size=12.5, header_size=13)
        deck.takeaway(s, "Contrat commun : fit(X) et score_samples(X), score élevé = suspect.",
                      accent=BLUE)
        deck.notes(s, """
Les cinq détecteurs partagent la même interface avec une convention unique : un score élevé signale une anomalie.
Isolation Forest isole les points par coupures aléatoires, One-Class SVM apprend une frontière autour du normal, et LOF compare la densité locale d'un flux à celle de ses 50 voisins.
L'autoencodeur est un réseau de neurones qui apprend à reconstruire le trafic normal ; un flux atypique est mal reconstruit.
K-means mesure la distance au centre de cluster le plus proche. Les hyperparamètres réglés sur la validation sont nu et gamma pour le SVM, 50 voisins pour LOF et 4 groupes pour K-means.
Nous allons maintenant voir comment transformer ces scores en décision binaire.
""")

        # ---------------- 8. Choix du seuil ----------------
        s = deck.slide("Le seuil fixe le compromis détection / fausses alertes",
                       "Source : results/figures/07_pr_roc.png ; s1_metrics.csv ; s1_threshold_drift.csv")
        deck.image_fit(s, FIGURES / "07_pr_roc.png", 0.55, 1.25, 8.05, 4.9)
        deck.card(s, 8.8, 1.25, 3.98, 2.55, "4 stratégies testées",
                  "• Percentiles du normal : 95, 99, 99,9\n"
                  "• FPR cible : 1 % et 0,1 %\n"
                  "• F1-max (réglage)\n"
                  "• Médiane + 3·MAD",
                  accent=BLUE, title_size=16, body_size=14)
        deck.card(s, 8.8, 3.95, 3.98, 2.2, "Référence : p99",
                  "Seuil au 99ᵉ percentile de la validation normale.\n"
                  "FPR test mesuré : 0,0105 à 0,0128\n"
                  "Dérive validation → test : +0,0005 à +0,0028",
                  accent=ALERT, title_size=16, body_size=14)
        deck.takeaway(s, "À FPR ≈ 1 %, le rappel reste plafonné entre 0,057 et 0,229.",
                      accent=ALERT)
        deck.notes(s, """
Le seuil n'est pas un détail : il détermine directement le nombre d'alertes que le SOC devra traiter.
Nous avons comparé quatre familles de stratégies, dont les percentiles du trafic normal, un FPR cible, le F1-max et la médiane plus trois écarts absolus à la médiane.
Nous retenons le p99 comme référence principale, car il correspond à environ un pour cent de fausses alertes sur la validation.
La dérive vers le test reste faible, entre 0,0005 et 0,0028 de FPR, mais le rappel demeure limité entre 0,057 et 0,229.
Regardons maintenant les performances globales des cinq modèles à ce seuil.
""")

        # ---------------- 9. Résultats globaux ----------------
        s = deck.slide("Résultats globaux — S1, seuil p99",
                       "Source : results/tables/s1_metrics.csv ; results/tables/summary.md")
        rows = []
        best = {
            "precision": ("autoencoder", "precision"),
            "recall": ("autoencoder", "recall"),
            "f1": ("autoencoder", "f1"),
            "pr_auc": ("lof", "pr_auc"),
            "fpr": ("one_class_svm", "fpr"),
            "ms": ("kmeans", "ms"),
        }
        ms = {"isolation_forest": "0,0130", "one_class_svm": "0,1000", "lof": "0,0516",
              "autoencoder": "0,0008", "kmeans": "0,0007"}
        hl = set()
        for i, m in enumerate(MODEL_ORDER):
            r = s1.loc[m]
            rows.append([MODEL_NAMES[m], fmt(r["precision"]), fmt(r["recall"]),
                         fmt(r["f1"]), fmt(r["pr_auc"]), fmt(r["fpr"], 4), ms[m]])
            for j, key in enumerate(["precision", "recall", "f1", "pr_auc", "fpr", "ms"], start=1):
                if best[key][0] == m:
                    hl.add((i, j))
        deck.table(s, 0.55, 1.25, 12.23, 2.55,
                   ["Modèle", "Précision", "Rappel", "F1", "PR-AUC", "FPR", "ms / flux"],
                   rows, col_widths=[2.65, 1.6, 1.6, 1.5, 1.6, 1.6, 1.68],
                   font_size=13.5, header_size=13.5, highlight=hl)
        deck.image_fit(s, tmp / "metrics.png", 0.55, 3.98, 7.35, 2.35)
        deck.card(s, 8.1, 4.02, 4.68, 2.25, "Lecture honnête",
                  "Meilleur F1 : autoencodeur 0,371\n"
                  "Meilleure PR-AUC : LOF 0,947\n"
                  "Aucun F1 ≥ 0,98 ni PR-AUC ≥ 0,99\n"
                  "La précision vient du déséquilibre du test",
                  accent=ALERT, title_size=16, body_size=14)
        deck.takeaway(s, "F1 maximal 0,371 : nous ne présentons aucun score proche de 100 %.",
                      accent=ALERT)
        deck.notes(s, """
À gauche du tableau, la précision atteint 0,984 pour l'autoencodeur, mais ce chiffre est trompeur : les flux normaux dominent le test.
Le rappel plafonne à 0,229 et le meilleur F1 est 0,371 pour l'autoencodeur. Le LOF obtient la meilleure PR-AUC à 0,947.
Aucun modèle n'atteint un F1 supérieur ou égal à 0,98 ni une PR-AUC supérieure ou égale à 0,99, ce qui répond directement à la règle de vérification du cours.
Le graphique confirme l'écart entre les modèles et la validation croisée à cinq plis montre la même tendance.
Nous détaillons maintenant le comportement famille par famille en scénario zero-day.
""")

        # ---------------- 10. Zero-day par famille ----------------
        s = deck.slide("Zero-day : toutes les familles ne se valent pas",
                       "Source : results/tables/s2_family_metrics.csv (seuil p99 ; remplace figure 11)")
        deck.image_fit(s, tmp / "heatmap.png", 0.55, 1.18, 8.35, 5.1)
        deck.card(s, 9.1, 1.25, 3.68, 1.55, "Bien détectée",
                  "Generic : 0,730 (autoencodeur)\n0,687 (LOF)",
                  accent="1E9E6A", title_size=16, body_size=15)
        deck.card(s, 9.1, 2.98, 3.68, 1.55, "Quasi invisible",
                  "Shellcode : 0,014 (autoencodeur)\n0,018 (LOF)",
                  accent=ALERT, title_size=16, body_size=15)
        deck.card(s, 9.1, 4.71, 3.68, 1.55, "Autre famille faible",
                  "Fuzzers : 0,039 (autoencodeur)\n0,021 (LOF)",
                  accent=ALERT, title_size=16, body_size=15)
        deck.takeaway(s, "Une famille jamais vue peut être bien détectée ou totalement manquée.",
                      accent=ALERT)
        deck.notes(s, """
Dans le scénario S2, une famille entière est retirée de l'entraînement et du réglage du seuil, puis évaluée comme attaque inédite.
La heatmap montre des écarts considérables : Generic est détectée avec un rappel de 0,730 par l'autoencodeur et 0,687 par le LOF.
À l'inverse, Shellcode reste quasi invisible avec 0,014 pour l'autoencodeur, et Fuzzers avec 0,039.
Ces familles produisent des flux trop proches du trafic normal pour être séparées sans apprentissage supervisé.
Nous allons maintenant quantifier le coût opérationnel des fausses alertes et l'effet de la pollution.
""")

        # ---------------- 11. Faux positifs et pollution ----------------
        s = deck.slide("Faux positifs et pollution de l'entraînement",
                       "Source : results/tables/s1_metrics.csv ; results/tables/s3_pollution.csv (figure 13)")
        deck.card(s, 0.55, 1.25, 5.55, 2.35, "Coût des faux positifs (autoencodeur, p99)",
                  "FPR = 0,0106 → 106 fausses alertes pour\n"
                  "10 000 flux normaux (taille du test normal).\n"
                  "Projection journalière : 0,0106 × N\n"
                  "[À COMPLÉTER : volume N de flux normaux/jour du réseau cible]",
                  accent=ALERT, title_size=16, body_size=14)
        deck.card(s, 0.55, 3.78, 5.55, 2.45, "Sensibilité à la prévalence",
                  "À FPR ≈ 0,01, la précision de l'autoencodeur\n"
                  "passe de 0,238 (1 % d'attaques) à 0,952\n"
                  "(50 % d'attaques) : la précision affichée\n"
                  "dépend du mélange du trafic, pas du modèle seul.",
                  accent=BLUE, title_size=16, body_size=14)
        deck.image_fit(s, tmp / "pollution.png", 6.35, 1.4, 6.43, 4.55)
        deck.text(s, 6.55, 5.95, 6.05, 0.3,
                  "Rappel de l'autoencodeur : 0,229 (0 %) → 0,043 (10 % de pollution)",
                  13, bold=True, color=NAVY)
        deck.takeaway(s, "À 10 % de pollution, la baseline non supervisée s'effondre.",
                      accent=ALERT)
        deck.notes(s, """
Le vrai problème opérationnel n'est pas la précision globale mais le volume d'alertes : à un FPR de 1,06 %, l'autoencodeur produit 106 fausses alertes sur les 10 000 flux normaux du test.
Nous ne connaissons pas le volume quotidien du réseau cible, nous laissons donc ce champ à compléter plutôt que d'inventer un nombre d'alertes par jour.
La sensibilité à la prévalence montre aussi que la précision varie fortement selon la proportion d'attaques, de 0,238 à 1 % jusqu'à 0,952 à 50 %.
Enfin, si des attaques se glissent dans l'entraînement, le rappel de l'autoencodeur chute de 0,229 à 0,043 à 10 % de pollution, avec le seuil pourtant figé à celui du modèle propre.
Passons à la vérification et à l'analyse critique.
""")

        # ---------------- 12. Vérification et analyse critique ----------------
        s = deck.slide("Vérification : constat → vérification → conclusion",
                       "Source : cv_summary.csv ; audit_decoupage.json ; sanity_ablation.csv ; prevalence_sweep.csv")
        rows = [
            ["Scores élevés ?",
             "CV 5 plis : AE F1 0,324 ± 0,022 ; LOF PR-AUC 0,780 ± 0,007 ; sanity_flags vide",
             "Aucun score proche de 100 % ; résultats stables"],
            ["Risque de fuite ?",
             "hash_overlaps = {} ; ablation ct_state_ttl (AE F1 0,371 → 0,337) ; RF 0,992 rejeté",
             "Protocole sain ; la RF 0,992 illustre une fuite"],
            ["Généralisation ?",
             "UNSW-NB15 (2015, synthétique) ; Worms = 171 flux ; prévalence variable",
             "Précision dépendante du jeu ; pas de garantie réelle"],
        ]
        deck.table(s, 0.55, 1.3, 12.23, 4.45,
                   ["Constat", "Vérification menée", "Conclusion"],
                   rows, col_widths=[2.2, 6.0, 4.03], font_size=13, header_size=14)
        deck.takeaway(s, "Un score élevé n'est accepté qu'après audit ; la fuite RF est rejetée.",
                      accent=ALERT)
        deck.notes(s, """
Nous appliquons la règle du cours avec le format constat, vérification, conclusion.
Premièrement, les meilleurs résultats ne sont pas proches de 100 % : la validation croisée à cinq plis et le fichier des signaux d'alerte, vide, confirment leur cohérence.
Deuxièmement, nous avons audité les recouvrements par hachage, retiré la variable la plus discriminante en ablation, et volontairement mesuré une sélection supervisée par Random Forest à 0,992 de PR-AUC : elle utilise l'étiquette, donc elle est rejetée comme fuite.
Troisièmement, le jeu date de 2015 et reste synthétique, avec des familles très rares ; nous ne prétendons donc pas à une généralisation garantie sur du trafic réel chiffré.
Voyons comment déployer malgré ces limites.
""")

        # ---------------- 13. Déploiement ----------------
        s = deck.slide("Proposition de déploiement en réseau réel",
                       "Source : results/figures/16_deploiement.png ; results/tables/s1_metrics.csv")
        boxes = [
            (0.55, 1.45, 2.1, "Sonde SPAN/TAP", "Copie du trafic", NAVY),
            (2.92, 1.45, 2.1, "Zeek / Suricata", "Extraction de flux", BLUE),
            (5.29, 1.45, 2.1, "Prétraitement", "Scaler du normal", BLUE),
            (7.66, 1.45, 2.1, "Détecteurs", "AE + LOF", ORANGE),
            (10.03, 1.45, 2.75, "SIEM / SOC", "Alerte + triage", ALERT),
        ]
        for i, (x, y, w, t, sub, col) in enumerate(boxes):
            deck.card(s, x, y, w, 1.25, t, sub, accent=col, title_size=15, body_size=13)
            if i < 4:
                deck.arrow(s, x + w + 0.04, y + 0.48, 0.2, 0.24)
        # boucle de retour
        deck.card(s, 5.05, 3.15, 7.73, 1.2, "Boucle analystes → réentraînement périodique",
                  "Retour des faux positifs vérifiés · rejet des flux labellisés attaque avant mise à jour du normal",
                  accent=BLUE, title_size=15, body_size=13)
        deck.card(s, 0.55, 3.15, 4.15, 1.2, "Garde-fou anti-pollution",
                  "Surveillance continue du FPR et gel du seuil p99",
                  accent=ALERT, title_size=15, body_size=13)
        deck.card(s, 0.55, 4.65, 5.9, 1.55, "Modèle recommandé : autoencodeur",
                  "Meilleur F1 (0,371), rappel 0,229, FPR 0,0106\n"
                  "et 0,0008 ms/flux en inférence",
                  accent=ORANGE, title_size=16, body_size=14)
        deck.card(s, 6.75, 4.65, 6.03, 1.55, "Modèle de secours : LOF",
                  "Meilleure PR-AUC (0,947) pour le tri des alertes\n"
                  "à faible taux de faux positifs",
                  accent="1E9E6A", title_size=16, body_size=14)
        deck.takeaway(s, "Déployer avec un seuil calibré et une boucle humaine, jamais en aveugle.")
        deck.notes(s, """
L'architecture proposée part d'une sonde SPAN ou TAP qui duplique le trafic vers un extracteur de flux comme Zeek ou Suricata.
Après le même prétraitement que celui validé en laboratoire, les flux sont scorés par nos détecteurs puis envoyés au SIEM pour triage par les analystes.
Nous recommandons l'autoencodeur en production pour son F1 et son temps d'inférence de 0,0008 milliseconde par flux, avec le LOF comme second avis grâce à sa PR-AUC de 0,947.
La boucle de retour est indispensable : les analystes valident les alertes et seuls des flux normaux certifiés alimentent le réentraînement, afin d'éviter la pollution.
Nous terminons par les enseignements et perspectives.
""")

        # ---------------- 14. Conclusion (fond sombre) ----------------
        s = deck.slide(dark=True)
        deck.text(s, 0.75, 0.5, 11.8, 0.7, "Conclusion et perspectives", 34,
                  bold=True, color=WHITE)
        ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.75), Inches(1.32),
                                Inches(3.6), Inches(0.035))
        ln.fill.solid(); ln.fill.fore_color.rgb = rgb(BLUE); ln.line.fill.background()
        deck.text(s, 0.75, 1.65, 11.8, 0.4, "Trois enseignements clés", 20,
                  bold=True, color="78B4FF")
        deck.bullets(s, 0.75, 2.15, 11.8, 2.2, [
            "Apprendre le normal ne suffit pas : F1 maximal 0,371 à ~1 % de FPR.",
            "Le seuil et la pollution pilotent le compromis détection / fausses alertes.",
            "La rigueur anti-fuite prime sur le score affiché.",
        ], size=19, color=WHITE, gap=14)
        deck.text(s, 0.75, 4.35, 11.8, 1.2,
                  "Perspectives : calibration adaptative du seuil, détection de dérive,\n"
                  "réentraînement robuste aux attaques, validation sur trafic réel chiffré.",
                  17, color="C7D8EC")
        deck.text(s, 0.75, 5.7, 11.8, 0.65,
                  "« Mieux vaut un score honnête qu'une détection annoncée parfaite. »",
                  22, bold=True, color="78B4FF")
        deck.text(s, 0.75, 6.55, 11.8, 0.4, "Merci — Questions ?", 20,
                  bold=True, color=WHITE)
        deck.text(s, 0.75, 7.06, 10.4, 0.3,
                  "BELMOKHTAR Lounes · BEN CHERIF Amine · encadrement Dr. CHERIFI", 12,
                  color="AFC3DC")
        deck.notes(s, """
Nous retenons trois enseignements. Premièrement, apprendre le seul trafic normal donne une précision élevée mais un rappel limité, avec un F1 maximal de 0,371 à environ un pour cent de fausses alertes.
Deuxièmement, le choix du seuil et la propreté des données d'entraînement sont aussi importants que l'algorithme lui-même.
Troisièmement, la rigueur anti-fuite est ce qui rend nos résultats crédibles face à un score supervisé artificiellement élevé.
Comme perspectives, nous proposons une calibration adaptative, la surveillance de dérive et une validation sur du trafic réel.
Merci pour votre attention, nous sommes prêts pour vos questions.
""")

        # ---------------- 15. Références ----------------
        s = deck.slide("Références et dépôt", "Toutes les métriques : results/tables/ ; figures : results/figures/")
        deck.text(s, 0.55, 1.2, 12.2, 0.35, "Publications et jeu de données", 18,
                  bold=True, color=NAVY)
        deck.bullets(s, 0.55, 1.65, 12.2, 2.9, [
            "Moustafa & Slay (2015). UNSW-NB15: a comprehensive data set for network intrusion detection systems. MILCOM.",
            "Liu, Ting & Zhou (2008). Isolation Forest. IEEE ICDM.",
            "Schölkopf et al. (2001). Estimating the Support of a High-Dimensional Distribution. Neural Computation.",
            "Breunig et al. (2000). LOF: Identifying Density-Based Local Outliers. SIGMOD.",
            "Goodfellow, Bengio & Courville (2016). Deep Learning, chapitre autoencodeurs. MIT Press.",
        ], size=14, gap=8)
        deck.text(s, 0.55, 4.55, 12.2, 0.35, "Ressources en ligne", 18,
                  bold=True, color=NAVY)
        deck.bullets(s, 0.55, 4.98, 12.2, 1.4, [
            "Jeu : https://research.unsw.edu.au/projects/unsw-nb15-dataset · Miroir : github.com/ColdAsYou165/dataset_UNSWNB15",
            "Classement train/test inversé : github.com/sheatsley/datasets · scikit-learn.org · pytorch.org",
            "[À COMPLÉTER : URL publique du dépôt Git du projet]",
        ], size=13, gap=6)
        deck.takeaway(s, "Chaque figure et chaque chiffre est traçable aux fichiers du dépôt.")
        deck.notes(s, """
Cette dernière diapositive rassemble les références utilisées : l'article fondateur du jeu UNSW-NB15, les articles des algorithmes non supervisés, ainsi que les miroirs et documentations des bibliothèques.
Nous laissons volontairement un champ à compléter pour l'URL publique du dépôt Git, afin de ne pas inventer une adresse qui n'existe pas encore.
Toutes les figures et tous les tableaux sont présents dans le dossier results du dépôt et traçables aux fichiers CSV et JSON.
Les annexes qui suivent répondent aux questions techniques les plus fréquentes du jury.
""")

        # ---------------- A1. Hyperparamètres ----------------
        s = deck.slide("A1 · Hyperparamètres retenus",
                       "Source : results/tables/best_hyperparameters.json ; src/models.py ; run_metadata.json")
        rows = [
            ["Isolation Forest", "n_estimators = 200 ; max_samples = 256 ; seed = 42"],
            ["One-Class SVM", "noyau RBF ; nu = 0,05 ; gamma = 0,05 (réglés sur validation)"],
            ["LOF", "n_neighbors = 50 ; novelty = True (réglé sur validation)"],
            ["Autoencodeur", "51→64→32→16→32→64→51 ; 40 époques ; batch = 512 ; lr = 10⁻³"],
            ["K-means", "n_clusters = 4 ; n_init = 10 ; distance normalisée par rayon"],
            ["Protocole", "graine 42 · CV 5 plis · bootstrap 200 · 40 époques AE"],
        ]
        deck.table(s, 0.55, 1.35, 12.23, 4.9, ["Modèle / réglage", "Valeurs"],
                   rows, col_widths=[3.1, 9.13], font_size=14, header_size=14)
        deck.takeaway(s, "Seuls nu, gamma, n_neighbors et k ont été optimisés sur la validation.")
        deck.notes(s, """
Cette annexe donne les hyperparamètres exacts pour chaque modèle afin que le jury puisse vérifier la reproductibilité.
La graine est fixée à 42 pour l'ensemble du pipeline, la validation croisée utilise cinq plis et les intervalles de confiance sont estimés par 200 tirages bootstrap.
Seuls quatre paramètres ont été réglés sur la validation : nu et gamma pour le SVM, le nombre de voisins pour LOF et le nombre de groupes pour K-means.
L'autoencodeur utilise une architecture symétrique de 51 à 16 dimensions cachées avec 40 époques.
""")

        # ---------------- A2. Audit anti-fuite ----------------
        s = deck.slide("A2 · Détails de l'audit anti-fuite",
                       "Source : audit_nettoyage.json ; audit_decoupage.json ; feature_selection_report.json ; sanity_flags.csv")
        deck.card(s, 0.55, 1.3, 5.95, 2.2, "Nettoyage et sélection",
                  "257 673 → 162 745 lignes ; 94 928 doublons ; identifiant retiré\n"
                  "60 → 58 (variance) → 51 variables\n"
                  "7 colonnes corrélées retirées (seuil 0,95)",
                  accent=BLUE, title_size=16, body_size=14)
        deck.card(s, 6.83, 1.3, 5.95, 2.2, "Découpage",
                  "Normal : 20 000 / 5 000 / 10 000\n"
                  "Attaques : 5 863 / 29 177 / 23 107\n"
                  "hash_overlaps = {} (audit par hachage)",
                  accent=BLUE, title_size=16, body_size=14)
        deck.card(s, 0.55, 3.75, 5.95, 2.2, "Tests de contrôle",
                  "sanity_flags.csv : vide (0 anomalie signalée)\n"
                  "Ablation ct_state_ttl : F1 AE 0,371 → 0,337\n"
                  "Bootstrap apparié : 200 tirages",
                  accent="1E9E6A", title_size=16, body_size=14)
        deck.card(s, 6.83, 3.75, 5.95, 2.2, "Fuite volontaire rejetée",
                  "Sélection supervisée par Random Forest :\n"
                  "PR-AUC 0,992 car elle exploite l'étiquette\n"
                  "→ résultat exclu de nos conclusions",
                  accent=ALERT, title_size=16, body_size=14)
        deck.takeaway(s, "L'audit documente à la fois la propreté du protocole et le contre-exemple rejeté.")
        deck.notes(s, """
Cette annexe détaille les audits. Le nettoyage retire l'identifiant et 94 928 doublons, puis la sélection passe de 60 à 51 variables sans regarder les étiquettes.
Le découpage est audité par hachage : aucun flux n'apparaît dans deux jeux à la fois.
Le fichier des signaux de contrôle est vide, l'ablation de la variable la plus discriminante ne fait baisser le F1 de l'autoencodeur que de 0,371 à 0,337, ce qui indique l'absence de variable unique trahissant la classe.
Enfin, la sélection supervisée par Random Forest atteint 0,992 de PR-AUC uniquement parce qu'elle utilise l'étiquette : nous la montrons comme contre-exemple, pas comme résultat.
""")

        # ---------------- A3. Matrices de confusion ----------------
        s = deck.slide("A3 · Matrices de confusion (S1, p99)",
                       "Source : results/tables/s1_metrics.csv (colonnes tp, fp, tn, fn)")
        rows = []
        hi = set()
        for i, m in enumerate(MODEL_ORDER):
            r = s1.loc[m]
            rows.append([MODEL_NAMES[m], f"{int(r['tp']):,}".replace(",", " "),
                         f"{int(r['fp']):,}".replace(",", " "),
                         f"{int(r['tn']):,}".replace(",", " "),
                         f"{int(r['fn']):,}".replace(",", " ")])
            if m == "autoencoder":
                hi.add((i, 1))
        deck.table(s, 0.55, 1.35, 12.23, 4.55,
                   ["Modèle", "TP (attaques détectées)", "FP (fausses alertes)",
                    "TN (normaux corrects)", "FN (attaques manquées)"],
                   rows, col_widths=[2.6, 2.5, 2.35, 2.4, 2.38],
                   font_size=14, header_size=13, highlight=hi)
        deck.takeaway(s, "L'autoencodeur détecte 6 678 attaques mais en manque 22 499 et génère 106 fausses alertes.")
        deck.notes(s, """
Ces matrices de confusion correspondent au seuil p99 sur le jeu de test S1, soit 10 000 flux normaux et 29 177 flux d'attaques.
L'autoencodeur obtient le plus grand nombre de vrais positifs, 6 678, avec 106 fausses alertes seulement.
Mais il manque tout de même 22 499 attaques, ce qui confirme que le problème principal reste le rappel et non le nombre d'alertes.
Les autres modèles détectent moins d'attaques avec un nombre de fausses alertes du même ordre, entre 105 et 128.
""")

        # ---------------- A4. Temps et matériel ----------------
        s = deck.slide("A4 · Temps de calcul et matériel",
                       "Source : s1_metrics.csv ; results/tables/summary.md ; run_metadata.json")
        rows = []
        for m in MODEL_ORDER:
            r = s1.loc[m]
            rows.append([MODEL_NAMES[m], f"{r['train_seconds']:.2f} s".replace(".", ","),
                         ms[m] + " ms"])
        deck.table(s, 0.55, 1.35, 7.2, 3.6,
                   ["Modèle", "Entraînement", "Inférence / flux"],
                   rows, col_widths=[2.6, 2.3, 2.3], font_size=14, header_size=14)
        deck.card(s, 8.05, 1.35, 4.73, 3.6, "Environnement réel",
                  "Python 3.14 · Windows 11\n"
                  "CPU Intel Core i5-1135G7\n"
                  "16 Go RAM · entraînement CPU\n"
                  "Durée totale du pipeline : 991,5 s\n"
                  "(~16 min 31, graine 42)",
                  accent=BLUE, title_size=16, body_size=14)
        deck.takeaway(s, "L'autoencodeur et K-means sont les plus rapides en inférence (≤ 0,0008 ms/flux).")
        deck.notes(s, """
Cette dernière annexe résume les temps mesurés sur la machine utilisée : Python 3.14 sous Windows 11, processeur i5-1135G7 et 16 gigaoctets de mémoire, sans accélération GPU.
L'entraînement de l'autoencodeur prend 33,88 secondes, contre 1,45 seconde pour Isolation Forest et 0,51 seconde pour K-means.
En inférence, l'autoencodeur et K-means sont les plus rapides avec respectivement 0,0008 et 0,0007 milliseconde par flux, tandis que le SVM demande 0,1000 milliseconde.
L'exécution complète du pipeline, incluant les trois scénarios, la validation croisée et les 18 figures, dure 991,5 secondes.
Cela conclut la présentation, merci pour votre écoute.
""")

    P.save(OUT)
    print(f"[save] {OUT} ({len(P.slides)} diapositives)")


if __name__ == "__main__":
    build()
