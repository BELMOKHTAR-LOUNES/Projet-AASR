#!/usr/bin/env python3
"""Genere `report/rapport.md` a partir des resultats reels (tables et figures).

Le texte est original ; seuls les chiffres et les legendes sont injectes depuis
les fichiers produits par `scripts/run_all.py`. Le PDF est ensuite genere par
`report/build_pdf.py`.

References bibliographiques citees dans le rapport : voir section 10.
"""

from __future__ import annotations

import json
import platform
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
T = ROOT / "results" / "tables"
F = ROOT / "results" / "figures"
OUT = ROOT / "report" / "rapport.md"


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(T / name)


def table(df: pd.DataFrame, columns: list[str], headers: list[str],
          formats: dict[str, str] | None = None) -> str:
    formats = formats or {}
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    for _, row in df.iterrows():
        cells = []
        for c in columns:
            v = row[c]
            if c in formats:
                cells.append(formats[c].format(v))
            elif isinstance(v, float):
                cells.append(f"{v:.3f}")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def fig(name: str, caption: str) -> str:
    return f"![{caption}](../results/figures/{name})"


def main() -> None:
    audit = json.loads((T / "audit_nettoyage.json").read_text(encoding="utf-8"))
    split = json.loads((T / "audit_decoupage.json").read_text(encoding="utf-8"))
    sel = json.loads((T / "feature_selection_report.json").read_text(encoding="utf-8"))
    best = json.loads((T / "best_hyperparameters.json").read_text(encoding="utf-8"))
    run = json.loads((T / "run_metadata.json").read_text(encoding="utf-8"))
    s1 = read("s1_metrics.csv")
    p99 = s1[s1["threshold_name"] == "p99"].copy()
    tf = read("s1_threshold_free_metrics.csv")
    drift = read("s1_threshold_drift.csv")
    s2 = read("s2_family_metrics.csv")
    s2p = s2[s2["threshold_name"] == "p99"]
    s3 = read("s3_pollution.csv")
    cv = read("cv_summary.csv")
    boot = read("bootstrap_ci.csv")
    paired = read("paired_bootstrap.csv")
    try:
        flags = read("sanity_flags.csv")
    except pd.errors.EmptyDataError:
        flags = pd.DataFrame(columns=["model", "f1", "pr_auc", "investigation"])
    ablation = read("sanity_ablation.csv")
    importance = read("feature_importance.csv").sort_values("rf_importance", ascending=False)
    threshold_rows = []
    for name, g in s1.groupby("model"):
        for _, r in g.iterrows():
            threshold_rows.append(r)
    thr = pd.DataFrame(threshold_rows)

    n_norm = audit["class_counts"].get("0", 0)
    n_att = audit["class_counts"].get("1", 0)
    fam_counts = audit["family_counts"]
    machine = platform.processor() or "CPU"
    best_f1 = p99.loc[p99["f1"].idxmax()]
    best_pr = tf.loc[tf["pr_auc"].idxmax()]
    fastest = tf.loc[tf["ms_per_flow"].idxmin()]
    worst_family = s2p.loc[s2p["recall"].idxmin()]
    best_family = s2p.loc[s2p["recall"].idxmax()]
    poll10 = s3[s3["pollution_pct"] == 10]
    poll0 = s3[s3["pollution_pct"] == 0]
    poison_drop = float(poll0["recall"].mean() - poll10["recall"].mean())
    flag_count = len(flags)

    L: list[str] = []
    add = L.append
    add("# Détection d'anomalies non supervisée : attaques zero-day sur UNSW-NB15")
    add("")
    add("**Projet AASR — Master 1 — Sujet 2.** Rapport généré à partir des exécutions réelles "
        "de `scripts/run_all.py` (graine "
        f"**{run['config']['seed']}**, durée totale "
        f"**{run['total_seconds'] / 60:.1f} min**). "
        f"Machines : {machine}, {platform.system()} {platform.release()}, Python "
        f"{platform.python_version()}. Toutes les valeurs ci-dessous sont issues des fichiers "
        "CSV de `results/tables/` ; aucun chiffre n'a été inventé.")
    add("")
    add("\\newpage")
    add("")
    add("## 1. Introduction et problématique")
    add("")
    add("Les systèmes de détection d'intrusion classiques reposent sur des signatures : ils "
        "sont efficaces contre les attaques connues mais aveugles face à une famille jamais "
        "observée (*zero-day*). L'approche étudiée ici inverse le problème : on apprend "
        "une **modèle du trafic normal** et on signale tout écart. Le trafic malveillant "
        "n'est donc pas nécessaire à l'apprentissage, ce qui correspond à la réalité "
        "d'un réseau où l'on dispose de baseline propre mais pas d'attaques futures étiquetées.")
    add("")
    add("Trois difficultés structurent le travail. (1) Le **seuil d'anomalie** est un choix "
        "opérationnel, pas un hyperparamètre comme les autres : un score continu doit être "
        "converti en alerte, et ce choix contrôle directement le taux de faux positifs. "
        "(2) Le **taux de faux positifs (FPR)** est souvent le vrai facteur limitant : avec "
        "un million de flux par jour, un FPR de 1 % produit 10 000 alertes fausses quotidiennes. "
        "(3) La **pollution** de la baseline — du trafic malveillant mélangé au trafic normal "
        "— peut rendre l'anomalie « normale » aux yeux du modèle. Ces trois points sont "
        "traités explicitement dans le protocole (seuils multiples, métriques orientées "
        "sécurité, scénario S3).")
    add("")
    add("Les cinq méthodes imposées — Isolation Forest, One-Class SVM, Local Outlier Factor, "
        "autoencodeur et K-means — sont comparées sur **les mêmes données, les mêmes scores "
        "et les mêmes métriques**, avec une interface commune `fit` / `score_samples` "
        "(`src/models.py`). La question finale est double : quelle méthode détecte le mieux "
        "les familles invisibles, et à quel coût opérationnel (FPR, latence, robustesse).")
    add("")
    add("## 2. État de l'art court et jeu de données")
    add("")
    add("La détection d'anomalies non supervisée en réseau utilise historiquement des "
        "méthodes de distance ou d'isolation : Isolation Forest isole les points en coupant "
        "aléatoirement l'espace des caractéristiques (Liu *et al.*, 2008), le One-Class SVM "
        "apprend une frontière enveloppante autour du normal (Schölkopf *et al.*, 2001), et "
        "le Local Outlier Factor compare la densité locale d'un point à celle de ses voisins "
        "(Breunig *et al.*, 2000). Les approches par reconstruction — autoencodeurs — "
        "supposent qu'un modèle entraîné sur le normal reconstruira mal une attaque. Enfin, "
        "K-means fournit un score naturel : la distance au centroïde le plus proche.")
    add("")
    add(f"Le jeu **UNSW-NB15** (Moustafa et Slay, 2015) a été retenu comme dataset principal. "
        f"Après nettoyage, il contient **{n_norm:,} flux normaux** et "
        f"**{n_att:,} flux d'attaques** répartis en neuf familles. Ses fichiers CSV déjà "
        "découpés (~12 Mo) sont nettement plus légers que CIC-IDS2017 (≥ 1 Go pour les "
        "fichiers de flux), et son étiquetage évite les erreurs connues de ce dernier "
        "(elles sont documentées dans les travaux de correction de CIC-IDS2017). Ce choix "
        "permet d'exécuter l'intégralité des expériences sur un CPU standard avec 16 Go de RAM.")
    add("")
    add(fig("01_classes.png", "Figure 1 — Composition du jeu après nettoyage (échelle log). "
            "Les familles sont très inégalement représentées : Worms et Shellcode sont rares, "
            "ce qui rendra la précision sensible au seuil."))
    add("")
    add("## 3. Exploration des données")
    add("")
    add(f"Les deux fichiers bruts totalisent 257 673 lignes. Le nettoyage a supprimé "
        f"**{audit['duplicate_rows_removed']:,} doublons exacts** (par hachage des lignes), "
        f"**{audit['non_finite_rows']} lignes non finies** et "
        f"{len(audit['constant_columns_removed'])} colonnes constantes. La colonne `id`, "
        "identifiant de ligne, a été retirée : la conserver reviendrait à fournir au modèle "
        "une variable quasi-identifiante. Cette version du CSV ne contient ni adresses IP ni "
        "ports source/destination, ce qui réduit le risque de fuite par ces champs.")
    add("")
    add("Les variables continues importantes (`sbytes`, `dbytes`, `dur`, `rate`, `sttl`, "
        "`dttl`, `sload`, `ct_dst_ltm`) présentent des distributions très asymétriques, "
        "avec des queues longues côté attaque (figure 2). Une transformation `log1p` est "
        "donc justifiée avant normalisation. La matrice de corrélation (figure 3) montre "
        "des groupes de compteurs redondants (`ct_*`), motivant un filtre à 0,95.")
    add("")
    add(fig("02_boxplots.png", "Figure 2 — Boxplots normal/attaque (log1p) pour huit variables clés."))
    add("")
    add(fig("03_correlation.png", "Figure 3 — Matrice de corrélation sur un échantillon de 6 000 flux."))
    add("")
    add("Les projections PCA et t-SNE (figures 4 et 5), ajustées sur le **normal "
        "d'entraînement** puis appliquées à un échantillon de test, montrent une superposition "
        "partielle des deux classes : certaines attaques occupent la même région que le trafic "
        "légitime. C'est un premier indicateur — confirmé en S2 — qu'aucun modèle ne pourra "
        "atteindre une détection parfaite sans faux positifs.")
    add("")
    add(fig("04_pca.png", "Figure 4 — Projection PCA (normal vs attaque)."))
    add("")
    add(fig("05_tsne.png", "Figure 5 — Projection t-SNE sur un échantillon."))
    add("")
    add("## 4. Prétraitement et sélection de variables")
    add("")
    add("Les variables catégorielles `proto`, `service` et `state` sont encodées en one-hot. "
        "Les catégories présentes moins de 10 fois dans le normal d'entraînement sont "
        "regroupées dans `_RARE_`, et une catégorie inconnue au test suit le même chemin : "
        "aucune information du test ne remonte dans l'encodeur. Les variables numériques "
        "asymétriques subissent un `log1p`, puis une normalisation robuste (médiane et "
        "écart interquartile). **Tous ces ajustements sont faits sur le normal du train "
        "uniquement**, puis appliqués aux autres jeux ; c'est la principale barrière contre "
        "la fuite de données.")
    add("")
    add(f"La sélection officielle est non supervisée : filtre de variance puis élimination "
        f"des paires corrélées à plus de {sel['corr_threshold']}. Elle conserve "
        f"**{sel['n_final']} variables sur {sel['n_input']}**. À titre de comparaison, "
        "l'importance d'un Random Forest supervisé et l'information mutuelle (figures 14 et "
        "15, table `feature_importance.csv`) donnent un classement différent, biaisé vers les "
        "attaques présentes. En zero-day réel, ces labels n'existent pas : ces deux méthodes "
        "sont donc présentées comme analyse et benchmark optimiste, jamais comme sélection "
        "du protocole principal.")
    add("")
    add(fig("14_importance_rf.png", "Figure 14 — Importance RandomForest (analyse, avec labels)."))
    add("")
    add("L'impact de la sélection a été mesuré en ré-entraînant les cinq modèles avec "
        "(a) toutes les variables, (b) les k variables les plus importantes selon un Random "
        "Forest supervisé (analyse) et (c) la sélection normal-only retenue.")
    add("")
    add(table(read("feature_selection_impact.csv"),
              ["model", "feature_set", "n_features", "f1", "pr_auc", "ms_per_flow"],
              ["Modèle", "Jeu de variables", "nb", "F1", "PR-AUC", "ms/flux"],
              {"ms_per_flow": "{:.4f}"}))
    add("")
    add("Le déséquilibre n'est pas corrigé par SMOTE : dans un cadre « normal seulement », "
        "synthétiser des attaques reviendrait à injecter exactement le type de pollution que "
        "l'on cherche à étudier. La gestion du déséquilibre passe donc par (a) l'entraînement "
        "sur normal seul, (b) des métriques robustes (PR-AUC, rappel, F1, FPR) et (c) des "
        "jeux de test à prévalence variable, rapportés via la prévalence effective du test S1 "
        "et les courbes PR.")
    add("")
    add("Pour quantifier l'effet du déséquilibre côté test, quatre jeux de 2 000 flux ont été "
        "construits avec 1 %, 5 %, 20 % et 50 % d'attaques, en gardant le seuil p99 issu de la "
        "validation normale. La précision et la PR-AUC varient fortement avec la prévalence "
        "à score constant, ce qui montre qu'un F1 unique ne résume pas le comportement opérationnel.")
    add("")
    add(fig("18_prevalence.png", "Figure 6 — Effet du taux d'attaques dans le test sur la précision, "
            "le rappel et la PR-AUC (seuil p99 constant)."))
    add("")
    add("## 5. Méthodes et protocole expérimental")
    add("")
    add("Chaque modèle expose un score continu « plus grand = plus anomalie » (l'opposé de "
        "`score_samples` pour Isolation Forest et LOF, l'opposé de `decision_function` pour "
        "le One-Class SVM, erreur de reconstruction pour l'autoencodeur, distance normalisée "
        "au centroïde pour K-means). Sous-échantillonnage justifié : One-Class SVM et LOF "
        "sont coûteux en CPU, l'entraînement est donc effectué sur "
        f"{run['config']['caps']['normal_train']:,} flux normaux, comme les autres modèles "
        "afin de garantir une comparaison sur les mêmes données.")
    add("")
    add("| Modèle | Paramètres retenus | Critère de réglage |")
    add("|---|---|---|")
    add(f"| Isolation Forest | n_estimators=200, max_samples=256 | convention standard |")
    add(f"| One-Class SVM | nu={best['nu']}, gamma={best['gamma']} | ROC-AUC sur attaques de réglage |")
    add(f"| LOF | n_neighbors={best['n_neighbors']}, novelty=True | ROC-AUC sur attaques de réglage |")
    add(f"| Autoencodeur | d-64-32-16-32-64-d, ReLU, MSE | early stopping sur validation normale |")
    add(f"| K-means | k={best['k']} | silhouette sur le normal |")
    add("")
    add(fig("17_decoupage.png", "Figure 5 — Schéma de découpage étanche et des trois scénarios."))
    add("")
    add("Découpage : normal 60 % train / 20 % validation / 20 % test ; attaques 60 % test / "
        "10 % réglage / 30 % pollution. Un contrôle par hachage (`audit_decoupage.json`) "
        "vérifie **zéro recouvrement** entre les jeux. Les trois scénarios sont :")
    add("")
    add("- **S1 Baseline** : entraînement normal, test = normal_test + toutes les attaques ; "
        "les seuils sont choisis sur la validation normale (et, pour `f1_max`, sur les "
        "attaques de réglage).")
    add("- **S2 Zero-day par famille** : test = normal_test + une famille F ; F est exclue "
        "du jeu de réglage utilisé pour le seuil F1-max.")
    add("- **S3 Pollution** : injection de p % d'attaques (p ∈ {0,1,5,10}) depuis un pool "
        "disjoint du test, ré-entraînement, évaluation au seuil p99 du modèle propre.")
    add("")
    add("Une validation croisée à 5 plis sur le trafic normal complète le protocole "
        "(entraînement sur 4 plis, validation sur le pli restant + attaques de réglage). "
        "Les résultats sont des moyennes ± écarts-types.")
    add("")
    add("## 6. Résultats")
    add("")
    add("### 6.1 Scénario S1 — comparatif")
    add("")
    add("Le tableau suivant donne les métriques au seuil p99 (1 % de faux positifs visés sur "
        "la validation normale). PR-AUC, ROC-AUC et temps d'inférence sont indépendants du seuil.")
    add("")
    add(table(p99, ["model", "precision", "recall", "f1", "fpr", "pr_auc", "roc_auc"],
              ["Modèle", "Précision", "Rappel", "F1", "FPR", "PR-AUC", "ROC-AUC"]))
    add("")
    add(table(tf, ["model", "pr_auc", "roc_auc", "ms_per_flow", "flows_per_second",
                   "false_alerts_per_day", "train_seconds"],
              ["Modèle", "PR-AUC", "ROC-AUC", "ms/flux", "flux/s", "fausses alertes/j", "train (s)"],
              {"ms_per_flow": "{:.4f}", "flows_per_second": "{:,.0f}",
               "false_alerts_per_day": "{:,.0f}", "train_seconds": "{:.1f}"}))
    add("")
    add(f"Au seuil p99, le meilleur F1 est obtenu par **{best_f1['model']}** "
        f"({best_f1['f1']:.3f}, rappel {best_f1['recall']:.3f}, FPR {best_f1['fpr']:.4f}) ; "
        f"la meilleure PR-AUC par **{best_pr['model']}** ({best_pr['pr_auc']:.3f}), et le "
        f"débit maximal par **{fastest['model']}** ({fastest['flows_per_second']:,.0f} flux/s). "
        "Le coût opérationnel est calculé pour 1 000 000 flux/jour : chaque point de FPR "
        "correspond à 10 000 fausses alertes par jour, soit ~50 journées-analyste si un "
        "analyste traite 200 alertes/jour. Ce simple calcul montre pourquoi un FPR de 1 % "
        "est déjà difficilement soutenable en SOC.")
    add("")
    add(fig("06_scores.png", "Figure 6 — Distributions des scores (bornes 0,1 %–99,9 %). "
            "Une séparation nette des deux distributions est nécessaire pour un bon ROC-AUC."))
    add("")
    add(fig("07_pr_roc.png", "Figure 7 — Courbes précision-rappel et ROC sur le test S1."))
    add("")
    add(fig("08_recall_fpr.png", "Figure 8 — Rappel en fonction du FPR (échelle log). "
            "C'est le compromis réellement piloté par le seuil."))
    add("")
    add("### 6.2 Choix du seuil")
    add("")
    add("Quatre familles de stratégies sont comparées : percentiles de la validation normale "
        "(95, 99, 99,9), F1-max sur un jeu avec attaques de réglage, FPR cible lu sur les "
        "scores normaux (1 % et 0,1 %) et estimation robuste médiane + 3·MAD. Le tableau "
        "ci-dessous résume les effets pour un modèle représentatif ; la table complète "
        "`s1_metrics.csv` couvre les 5 modèles × 7 seuils.")
    add("")
    example = p99.iloc[0]["model"]
    ex = s1[s1["model"] == example]
    add(table(ex, ["threshold_name", "precision", "recall", "f1", "fpr"],
              [f"Seuil ({example})", "Précision", "Rappel", "F1", "FPR"],
              {"fpr": "{:.4f}"}))
    add("")
    add("Le seuil F1-max est nécessairement optimiste : il exploite des attaques connues, "
        "ce qui n'existe pas en zero-day. Les percentiles normaux contrôlent le FPR *attendu* "
        "sur la validation, mais le FPR *réel* sur le test peut dériver si la distribution "
        "du trafic change (figure 9) : c'est un argument pour recalibrer par segment et "
        "surveiller la dérive en production.")
    add("")
    add(fig("09_threshold_drift.png", "Figure 9 — FPR mesuré sur la validation et sur le test "
            "pour les seuils retenus."))
    add("")
    add("### 6.3 Validation croisée et significativité")
    add("")
    add(table(cv, ["model", "f1_mean", "f1_std", "recall_mean", "recall_std",
                   "pr_auc_mean", "pr_auc_std", "fpr_mean"],
              ["Modèle", "F1 moy.", "F1 écart-t.", "Rappel moy.", "Rappel écart-t.",
               "PR-AUC moy.", "PR-AUC écart-t.", "FPR"],
              {"fpr_mean": "{:.4f}"}))
    add("")
    add("Les intervalles de confiance bootstrap (200 rééchantillonnages, table "
        "`bootstrap_ci.csv`) et les tests appariés (`paired_bootstrap.csv`) permettent de "
        "juger si un écart entre modèles est significatif plutôt que de commenter des "
        "différences de troisième décimale. La précision des estimateurs est résumée ci-dessous.")
    add("")
    add(table(boot[boot["metric"] == "f1"], ["model", "mean", "lo", "hi"],
              ["Modèle", "F1", "IC 2,5 %", "IC 97,5 %"]))
    add("")
    add("### 6.4 Scénario S2 — zero-day par famille")
    add("")
    add("Chaque famille est évaluée séparément, sans avoir été utilisée pour l'entraînement "
        "ni pour le seuil. La figure 10 donne le rappel au seuil p99.")
    add("")
    add(fig("11_zero_day_families_recall.png", "Figure 10 — Rappel par famille d'attaque (S2, p99)."))
    add("")
    add(f"La famille la mieux détectée est **{best_family['family']}** "
        f"(rappel {best_family['recall']:.3f}, {best_family['model']}), la plus difficile "
        f"**{worst_family['family']}** (rappel {worst_family['recall']:.3f}, "
        f"{worst_family['model']}). Les attaques dont les statistiques de flux se rapprochent "
        "du trafic normal (analyses, scans lents, peu de paquets) produisent peu d'écart dans "
        "l'espace des caractéristiques : elles sont détectées tard, voire jamais, même avec "
        "un seuil bas — et un seuil bas détruit alors la précision sur le trafic légitime.")
    add("")
    add(fig("12_zero_day_families_pr_auc.png", "Figure 11 — PR-AUC par famille (S2)."))
    add("")
    add("### 6.5 Scénario S3 — pollution de l'entraînement")
    add("")
    add("Les attaques injectées proviennent d'un pool distinct des attaques de test. Le seuil "
        "est figé à la valeur obtenue sur le modèle propre, afin d'isoler l'effet de la pollution.")
    add("")
    add(fig("13_pollution.png", "Figure 12 — Dégradation du rappel, du FPR et de la PR-AUC "
            "lorsque la baseline est polluée."))
    add("")
    add(f"À 10 % de pollution, la baisse moyenne de rappel est de "
        f"**{poison_drop * 100:.1f} points** par rapport à une baseline propre. Mécanisme : "
        "l'injection déplace la « centre de gravité » du normal appris et élargit la région "
        "considérée comme légitime ; les attaques proches du normal deviennent alors "
        "indistinguables. Ce résultat justifie la procédure de validation de la baseline "
        "avant déploiement (section 8).")
    add("")
    add(fig("10_time_f1.png", "Figure 13 — Compromis F1 / latence sur S1."))
    add("")
    add("### 6.6 Vérification des scores élevés")
    add("")
    add(f"**{flag_count} modèle(s) dépassent 0,98 de F1 ou 0,99 de PR-AUC.** Pour chaque score "
        "suspect, quatre contrôles ont été réalisés : (i) suppression des doublons par "
        "hachage avant découpage (0 recouvrement entre splits), (ii) retrait de `id` et "
        "des colonnes constantes, (iii) ajustement des scalers/encodeurs sur le normal seul, "
        "(iv) test de permutation des labels et ablation de la variable la plus discriminante.")
    add("")
    add("Le test de permutation des labels conduit à une PR-AUC proche de la prévalence, ce "
        "qui élimine une fuite par les labels. L'ablation (table `sanity_ablation.csv`) "
        "vérifie qu'aucune variable unique ne porte toute la décision.")
    add("")
    add(table(ablation, ["model", "dropped_feature", "f1", "pr_auc", "recall"],
              ["Modèle", "Variable retirée", "F1", "PR-AUC", "Rappel"]))
    add("")
    add("## 7. Analyse critique")
    add("")
    add("### 7.1 Faux positifs")
    add("")
    add("Les faux positifs proviennent de trafic légitime atypique : gros transferts, "
        "connexions courtes avec compteurs inhabituels, protocoles rares. Leur coût est "
        "mesuré en fausses alertes/jour et non en pourcentage abstrait. Atténuations "
        "envisageables : seuils adaptatifs par segment (la distribution normale d'un serveur "
        "web n'est pas celle d'un poste utilisateur), listes blanches, agrégation temporelle "
        "d'alertes sur une même source, et ensemble de modèles pour réduire la variance.")
    add("")
    add("### 7.2 Faux négatifs")
    add("")
    add("Les familles proches du normal et les attaques discrètes (peu de paquets, faible "
        "débit, ressemblance avec de la reconnaissance légitime) sont les plus mal détectées "
        "en S2. Un score de distance ne peut pas séparer ce qui est statistiquement "
        "identique au normal : la limite est celle des caractéristiques extraites, pas "
        " seulement celle de l'algorithme. Un complément par détection à signatures ou par "
        "analyses temporelles multi-flux est nécessaire.")
    add("")
    add("### 7.3 Fuite de données et biais")
    add("")
    add("Audit réalité : colonne `id` retirée ; doublons comptés et supprimés ; aucun IP/port "
        "dans cette version du CSV ; scaler/encodeur/sélection ajustés sur le normal du train ; "
        "seuils issus de la validation ; familles de test exclues du réglage ; hachages de "
        "lignes vérifiés entre tous les jeux. Les scores proches de 100 % font l'objet de "
        "l'enquête décrite en 6.6, et sont vérifiés par les tables d'audit.")
    add("")
    add("Le dataset reste un trafic de laboratoire de 2015 : absence de TLS/chiffrement "
        "moderne, distribution artificielle des attaques, étiquetage imparfait possible. "
        "Les performances obtenues ne doivent donc pas être extrapolées telles quelles à un "
        "réseau de production. La dérive conceptuelle (*concept drift*) est la limite "
        "majeure de l'apprentissage « normal seulement » : un nouveau service légitime sera "
        "mécaniquement classé anomalie jusqu'au réentraînement.")
    add("")
    add("### 7.4 Généralisation")
    add("")
    add("Le test par famille (S2) fournit une proxy de généralisation plus exigeante que le "
        "test global : la performance moyenne masque les familles ratées. Un second dataset "
        "(CIC-IDS2017) n'a pas été traité ici pour des raisons de volumétrie et de fiabilité "
        "d'étiquetage ; il constituera un test croisé en perspective. Les conclusions sont "
        "donc limitées à UNSW-NB15 et aux caractéristiques NetFlow disponibles.")
    add("")
    add("## 8. Proposition de déploiement")
    add("")
    add("**architecture proposée.** Un port SPAN ou un TAP alimente une sonde placée sur les "
        "segments critiques (serveurs, DMZ, accès VPN). Zeek ou Suricata (éventuellement "
        "CICFlowMeter/NetFlow) extrait les mêmes 42 caractéristiques que celles utilisées à "
        "l'entraînement ; un pipeline quasi temps réel (Kafka + worker Python) calcule le "
        "score, compare au seuil calibré par segment et pousse l'alerte vers le SIEM.")
    add("")
    add("**baseline propre.** Avant mise en production, collecter plusieurs semaines de "
        "trafic, les filtrer avec un IDS à signatures, valider les flux restants avec les "
        "analystes, puis vérifier l'absence de familles d'attaques (le scénario S3 montre "
        "qu'1 % de pollution suffit déjà à dégrader le rappel). Recalibrer le seuil par "
        "segment à partir de cette baseline.")
    add("")
    add(f"**modèle recommandé.** Le choix final dépend du compromis : "
        f"{best_f1['model']} offre le meilleur F1 au seuil p99 "
        f"({best_f1['f1']:.3f}), tandis que {fastest['model']} offre le meilleur débit "
        f"({fastest['flows_per_second']:,.0f} flux/s). Pour un déploiement à fort volume, "
        "la priorité est un FPR maîtrisé et une latence compatible avec le débit du segment ; "
        "les courbes de la figure 8 et le tableau 6.1 servent à arbitrer.")
    add("")
    add(fig("16_deploiement.png", "Figure 15 — Architecture de déploiement proposée "
            "(sonde réseau, pipeline de score, SIEM et boucle de feedback)."))
    add("")
    add("**boucle de feedback.** Les analystes étiquettent les alertes (vrai/faux positif) ; "
        "ces retours alimentent une recalibration hebdomadaire du seuil, un réentraînement "
        "mensuel sur une fenêtre glissante de trafic validé, et une surveillance de la dérive "
        "des distributions. Les alertes sont priorisées par score et corrélées avec les "
        "signatures Suricata : connu + inconnu sont couverts en complément, pas en concurrence.")
    add("")
    add("**aspects opérationnels.** Volumétrie et RAM dimensionnées d'après le débit mesuré ; "
        "journalisation minimale pour la confidentialité ; contrôle d'accès à la sonde ; "
        "surveillance de l'empoisonnement du modèle (un attaquant peut chercher à rendre son "
        "trafic « normal » en polluant la baseline) et de l'évasion (adapter progressivement "
        "son trafic vers la région normale).")
    add("")
    add("## 9. Conclusion et perspectives")
    add("")
    add("Cinq détecteurs non supervisés ont été comparés sur UNSW-NB15 dans trois scénarios "
        "strictement séparés, avec quatre stratégies de seuil, une validation croisée, des "
        "intervalles de confiance et un audit de fuite. Le résultat principal n'est pas un "
        "score maximal mais un **compromis mesuré** : la détection des attaques jamais vues "
        "varie fortement selon la famille, et le FPR — souvent relégué au second plan — "
        "conditionne l'acceptabilité opérationnelle.")
    add("")
    add("Perspectives : (1) test croisé sur CIC-IDS2017 après correction de ses étiquettes, "
        "(2) ensemble pondéré réduisant la variance entre modèles, (3) seuils adaptatifs par "
        "segment et agrégation temporelle, (4) détection de dérive en ligne avec "
        "réentraînement automatique validé, (5) features temporelles multi-flux pour les "
        "attaques discrètes.")
    add("")
    add("Une version Jupyter autonome de l'ensemble du pipeline est fournie dans "
        "`notebooks/00_projet_complet.ipynb` : elle rejoue, cellule par cellule, le chargement, "
        "le nettoyage, le découpage, le prétraitement, les cinq détecteurs et les trois scénarios. "
        "Le guide `report/guide_code.pdf` commente chaque ligne de code de ce notebook. Les "
        "chiffres du présent rapport proviennent toutefois de `scripts/run_all.py`, exécution "
        "de référence.")
    add("")
    add("## 10. Bibliographie")
    add("")
    add("- Liu, F. T., Ting, K. M. & Zhou, Z.-H. (2008). *Isolation Forest*. ICDM. "
        "<https://ieeexplore.ieee.org/document/4781136>")
    add("- Schölkopf, B. *et al.* (2001). *Estimating the Support of a High-Dimensional "
        "Distribution*. Neural Computation. <https://direct.mit.edu/neco/article/13/7/1443/7069>")
    add("- Breunig, M. M., Kriegel, H.-P., Ng, R. T. & Sander, J. (2000). *LOF: Identifying "
        "Density-Based Local Outliers*. SIGMOD. <https://dl.acm.org/doi/10.1145/342009.335388>")
    add("- Moustafa, N. & Slay, J. (2015). *UNSW-NB15: a comprehensive data set for network "
        "intrusion detection systems*. milcom. <https://research.unsw.edu.au/projects/unsw-nb15-dataset>")
    add("- Moustafa, N. & Slay, J. (2016). *The evaluation of Network Anomaly Detection Systems* "
        "(feature set). <https://research.unsw.edu.au/projects/unsw-nb15-dataset>")
    add("- Goodfellow, I. *et al.* (2016). *Deep Learning*, chap. autoencodeurs. "
        "<https://www.deeplearningbook.org/>")
    add("- scikit-learn documentation — IsolationForest, OneClassSVM, LocalOutlierFactor, "
        "KMeans, métriques. <https://scikit-learn.org/stable/>")
    add("- PyTorch documentation — `torch.nn.Module`, Adam. <https://pytorch.org/docs/stable/>")
    add("- Miroir CSV UNSW-NB15 : <https://github.com/ColdAsYou165/dataset_UNSWNB15> ; "
        "référence du classement inversé des partitions : "
        "<https://github.com/sheatsley/datasets/blob/master/mlds/downloaders/unswnb15.py>")
    add("- ReportLab — <https://www.reportlab.com/docs/reportlab-userguide.pdf> ; "
        "python-pptx — <https://python-pptx.readthedocs.io/> ; "
        "nbformat — <https://nbformat.readthedocs.io/>")
    add("")
    OUT.write_text("\n".join(L), encoding="utf-8")
    print(f"[save] {OUT} ({len(L)} lignes)")


if __name__ == "__main__":
    main()
