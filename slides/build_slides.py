#!/usr/bin/env python3
"""Genere le support de soutenance (PPTX) a partir des resultats reels.

Reference : https://python-pptx.readthedocs.io/
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Cm, Pt

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT.parent / "results"
TABLES = RESULTS / "tables"
FIGURES = RESULTS / "figures"
OUT = ROOT / "soutenance.pptx"

BLUE = RGBColor(29, 53, 87)
ACCENT = RGBColor(43, 123, 186)
GREY = RGBColor(80, 90, 100)


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES / name)


def add_title(slide, title: str, subtitle: str | None = None):
    box = slide.shapes.add_textbox(Cm(1.0), Cm(0.5), Cm(31), Cm(1.6))
    p = box.text_frame.paragraphs[0]
    p.text = title
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = BLUE
    if subtitle:
        p2 = box.text_frame.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(13)
        p2.font.color.rgb = GREY


def add_bullets(slide, items: list[str], left=1.0, top=2.4, width=31, height=12,
                size=16):
    box = slide.shapes.add_textbox(Cm(left), Cm(top), Cm(width), Cm(height))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = "• " + item
        p.font.size = Pt(size)
        p.space_after = Pt(9)
    return box


def add_image(slide, name: str, left=1.0, top=2.4, width=20, height=None):
    path = FIGURES / name
    if not path.exists():
        return
    if height is None:
        slide.shapes.add_picture(str(path), Cm(left), Cm(top), width=Cm(width))
    else:
        slide.shapes.add_picture(str(path), Cm(left), Cm(top), width=Cm(width),
                                 height=Cm(height))


def add_table(slide, df: pd.DataFrame, left=1.0, top=3.0, width=31, height=10,
              font=10):
    rows, cols = df.shape[0] + 1, df.shape[1]
    shape = slide.shapes.add_table(rows, cols, Cm(left), Cm(top), Cm(width), Cm(height))
    table = shape.table
    for j, col in enumerate(df.columns):
        cell = table.cell(0, j)
        cell.text = str(col)
        for p in cell.text_frame.paragraphs:
            for r in p.runs:
                r.font.bold = True
                r.font.size = Pt(font)
                r.font.color.rgb = RGBColor(255, 255, 255)
    for i in range(rows - 1):
        for j in range(cols):
            cell = table.cell(i + 1, j)
            cell.text = str(df.iloc[i, j])
            for p in cell.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(font)
    return table


def add_footer(slide, number: int):
    box = slide.shapes.add_textbox(Cm(1), Cm(18.3), Cm(31), Cm(0.8))
    p = box.text_frame.paragraphs[0]
    p.text = f"Projet AASR - Sujet 2 - detection d'anomalies zero-day  |  {number}"
    p.font.size = Pt(9)
    p.font.color.rgb = GREY
    p.alignment = PP_ALIGN.RIGHT


def main() -> None:
    prs = Presentation()
    prs.slide_width = Cm(33.87)
    prs.slide_height = Cm(19.05)
    blank = prs.slide_layouts[6]

    audit = json.loads((TABLES / "audit_nettoyage.json").read_text(encoding="utf-8"))
    splits = json.loads((TABLES / "audit_decoupage.json").read_text(encoding="utf-8"))
    meta = json.loads((TABLES / "run_metadata.json").read_text(encoding="utf-8"))
    s1 = _read("s1_metrics.csv")
    p99 = s1[s1["threshold_name"] == "p99"].copy()
    tf = _read("s1_threshold_free_metrics.csv")
    families = sorted(audit["family_counts"])
    n_normal = audit["class_counts"].get("0", 0)
    n_attack = audit["class_counts"].get("1", 0)

    def new(title, subtitle=None):
        s = prs.slides.add_slide(blank)
        add_title(s, title, subtitle)
        add_footer(s, len(prs.slides))
        return s

    # 1 - Titre
    s = prs.slides.add_slide(blank)
    box = s.shapes.add_textbox(Cm(2), Cm(5), Cm(29), Cm(8))
    for i, (txt, sz) in enumerate([
        ("Detection d'anomalies non supervisée", 36),
        ("Attaques zero-day sur trafic réseau (UNSW-NB15)", 24),
        ("Projet AASR - Master 1 - Soutenance", 16),
        (f"Graine {meta['config']['seed']} - resultats reproductibles", 12),
    ]):
        p = box.text_frame.paragraphs[0] if i == 0 else box.text_frame.add_paragraph()
        p.text = txt
        p.font.size = Pt(sz)
        p.font.bold = i < 2
        p.font.color.rgb = BLUE if i < 2 else GREY

    # 2 - Problematique
    s = new("1. Problématique", "Pourquoi détecter l'inconnu ?")
    add_bullets(s, [
        "Les IDS à signatures échouent face aux attaques jamais vues (zero-day).",
        "Hypothèse : entraîner sur du trafic NORMAL uniquement permet de flaguer tout écart.",
        "Cinq méthodes comparées : Isolation Forest, One-Class SVM, LOF, autoencodeur, K-means.",
        "Le vrai problème opérationnel : le taux de faux positifs (FPR), pas seulement le F1.",
        "Trois points de vigilance : seuil, FPR élevé, pollution du jeu d'entraînement.",
    ])

    # 3 - Donnees
    s = new("2. Jeu de données UNSW-NB15", "Choix justifié : CSV légers, 9 familles d'attaques")
    add_bullets(s, [
        f"{n_normal:,} flux normaux et {n_attack:,} flux d'attaques après nettoyage.",
        f"{audit['duplicate_rows_removed']:,} doublons supprimés, {len(audit['constant_columns_removed'])} colonnes constantes retirées.",
        "Familles : " + ", ".join(f for f in families if f != "Normal") + ".",
        "CIC-IDS2017 écarté : volumétrie ≥ 1 Go et erreurs d'étiquetage documentées.",
        "Identifiant `id` supprimé ; IP/ports absents de cette version du CSV.",
    ], size=15)

    # 4 - Protocole
    s = new("3. Protocole zero-day et anti-fuite", "Aucun échantillon de test ne sert au réglage")
    add_image(s, "17_decoupage.png", top=2.6, width=22)
    add_bullets(s, [
        "Normal : 60 % train / 20 % validation (seuil) / 20 % test.",
        "Attaques : 3 pools disjoints — test (60 %), réglage (10 %), pollution (30 %).",
        "S1 baseline : entraînement normal, test = normal + toutes les attaques.",
        "S2 leave-one-family-out : une famille F jamais utilisée, même pour le seuil F1-max.",
        "S3 pollution : 0 / 1 / 5 / 10 % d'attaques injectées dans le train.",
        "Scaler, encodeur et sélection de variables ajustés sur le NORMAL du train uniquement.",
    ], left=23.5, top=3.0, width=9, size=12)

    # 5 - Methodes
    s = new("4. Méthodes comparées", "Interface commune : score continu, plus grand = plus anomalie")
    add_table(s, pd.DataFrame([
        ["Isolation Forest", "-score_samples", "200 arbres, max_samples=256"],
        ["One-Class SVM", "-decision_function", "RBF, sous-échantillonnage"],
        ["LOF (novelty)", "-score_samples", "n_neighbors optimisé"],
        ["Autoencodeur", "erreur MSE", "d-64-32-16-32-64-d, early stopping"],
        ["K-means", "distance au centroïde / rayon", "k par silhouette"],
    ], columns=["Modèle", "Score", "Réglage"]), top=3.2, height=9, font=11)
    add_bullets(s, ["Validation croisée 5 plis sur le normal, moyenne ± écart-type."],
                top=13.0, size=13)

    # 6 - Selection
    sel = json.loads((TABLES / "feature_selection_report.json").read_text(encoding="utf-8"))
    s = new("5. Prétraitement et sélection", "Tout est ajusté sur le trafic normal")
    add_bullets(s, [
        f"Variables conservées : {sel['n_final']} / {sel['n_input']} "
        f"(variance + corrélation > {sel['corr_threshold']}).",
        "log1p sur les variables asymétriques, RobustScaler, one-hot des catégories rares.",
        "Comparaison avec importance RandomForest / information mutuelle : analyse seulement.",
        "Risque documenté : en zero-day réel, les labels des attaques futures sont absents.",
    ], size=15)

    # 7 - Resultats S1
    s = new("6. Résultats S1 - comparatif", "Seuil p99 estimé sur la validation normale")
    cols = ["model", "precision", "recall", "f1", "fpr"]
    tab = p99[cols].round(3).rename(columns={"model": "modèle", "precision": "précision",
                                            "fpr": "FPR"})
    add_table(s, tab, top=2.8, height=8.5, font=11)
    add_bullets(s, ["PR-AUC et ROC-AUC sont seuil-indépendants (table `s1_threshold_free_metrics.csv`)."],
                top=12.2, size=13)

    # 8 - Courbes
    s = new("7. Courbes PR / ROC", "Comparaison indépendante du seuil")
    add_image(s, "07_pr_roc.png", top=3.0, width=31)

    # 9 - Seuils
    s = new("8. Choix du seuil et dérive du FPR", "4 stratégies : percentile, F1-max, FPR cible, MAD")
    add_image(s, "09_threshold_drift.png", top=2.8, width=24)
    add_bullets(s, [
        "Le seuil F1-max est optimiste : il utilise des attaques de réglage.",
        "Le percentile sur la validation normale contrôle directement le FPR visé.",
    ], left=25, top=3.2, width=8, size=12)

    # 10 - Zero-day
    s = new("9. Résultats S2 - zero-day par famille", "Rappel au seuil p99 (famille jamais vue)")
    add_image(s, "11_zero_day_families_recall.png", top=2.8, width=26)

    # 11 - Pollution
    s = new("10. Résultats S3 - pollution", "Dégradation mesurée en ré-entraînant tous les modèles")
    add_image(s, "13_pollution.png", top=2.8, width=31)

    # 12 - Analyse critique
    s = new("11. Analyse critique", "Ce que les chiffres ne disent pas")
    add_bullets(s, [
        "Faux positifs : trafic normal atypique (débits, compteurs de connexions) ; mitigation par seuils adaptatifs et agrégation temporelle.",
        "Faux négatifs : familles proches du normal (Analysis, Shellcode, Worms) et attaques discrètes.",
        "Audit de fuite : doublons, id, scaler, sélection, permutation des labels et ablation documentés.",
        "Biais : trafic de laboratoire (2015), pas de chiffrement moderne, distribution artificielle des attaques.",
        "Dérive conceptuelle : un nouveau trafic légitime sera classé anomalie.",
    ], size=14)

    # 13 - Deployement
    s = new("12. Proposition de déploiement", "Sonde réseau + pipeline quasi temps réel")
    add_image(s, "16_deploiement.png", top=2.6, width=20)
    add_bullets(s, [
        "Sonde SPAN/TAP sur les segments critiques ; extraction Zeek / Suricata / NetFlow.",
        "Baseline normale propre collectée puis validée par les analystes (lien avec la pollution).",
        "Modèle recommandé selon le compromis détection / FPR / latence (voir tableau S1).",
        "Calibration du seuil par segment, feedback SOC, réentraînement périodique.",
        "Combinaison IDS à signatures (connu) + anomalie (inconnu) ; intégration SIEM.",
        "Volumétrie, confidentialité, évasion et empoisonnement du modèle à surveiller.",
    ], left=21.5, top=3.0, width=11, size=12)

    # 14 - Conclusion
    best = p99.sort_values("f1", ascending=False).iloc[0]
    s = new("13. Conclusion", "Synthèse honnête")
    add_bullets(s, [
        f"Meilleur F1 au seuil p99 : {best['model']} ({best['f1']:.3f}), "
        f"rappel {best['recall']:.3f}, FPR {best['fpr']:.4f}.",
        "Le FPR reste le critère limitant pour un déploiement SOC réel.",
        "Aucun score proche de 100 % n'est accepté sans enquête (doublons, fuite, ablation).",
        "Perspectives : second dataset, ensemble de modèles, seuils adaptatifs, test en ligne.",
    ], size=15)

    # Annexes
    s = new("Annexe A - Hyperparamètres et validation croisée")
    cv = _read("cv_summary.csv")
    add_table(s, cv[["model", "f1_mean", "f1_std", "pr_auc_mean", "pr_auc_std"]].round(3),
              top=3.0, height=9, font=10)

    s = new("Annexe B - Vérification des scores élevés")
    add_bullets(s, [
        "Test de permutation des labels : PR-AUC attendue proche de la prévalence des attaques.",
        "Ablation de la variable la plus discriminante :voir `sanity_ablation.csv`.",
        "Contrôle des doublons et recouvrements par hachage : `audit_*.json` (0 recouvrement).",
        "Toutes les figures et tables sont régénérées par `python scripts/run_all.py`.",
    ], size=14)

    prs.save(OUT)
    print(f"[save] {OUT} ({len(prs.slides)} diapositives)")


if __name__ == "__main__":
    main()
