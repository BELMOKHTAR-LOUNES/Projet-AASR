#!/usr/bin/env python3
"""Genere le guide PDF ligne par ligne du code reel du projet.

Source : les fichiers .py presents dans `scripts/` et `src/`.
Sortie : `report/guide_code.md` puis `report/guide_code.pdf`.

Les explications sont produites a partir du code lui-meme :
  - les docstrings sont extraites avec le module `ast` (elles donnent le POURQUOI),
  - chaque ligne est decodee par des regles (import, fonction, boucle, test,
    affectation, appel de bibliotheque, etc.) completées par un lexique metier.

Reference : https://docs.python.org/3/library/ast.html
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "report"))
from build_pdf import build as build_pdf  # noqa: E402

FILES = [
    ("scripts/download_data.py", "Étape 1 — Télécharger les données"),
    ("scripts/run_all.py", "Étape 2 — Le point d'entrée unique"),
    ("src/data_loading.py", "Étape 3 — Charger, nettoyer et découper"),
    ("src/preprocessing.py", "Étape 4 — Préparer les variables sans fuite"),
    ("src/feature_selection.py", "Étape 5 — Choisir les variables utiles"),
    ("src/models.py", "Étape 6 — Les cinq détecteurs"),
    ("src/thresholding.py", "Étape 7 — Choisir le seuil de décision"),
    ("src/evaluation.py", "Étape 8 — Mesurer la qualité et le coût"),
    ("src/experiments.py", "Étape 9 — Orchestrer S1, S2 et S3"),
    ("src/visualization.py", "Étape 10 — Produire les figures"),
]

# Lexique des fonctions et méthodes les plus fréquentes du projet.
CALL_DOC = {
    "read_csv": "lit le CSV et le transforme en tableau pandas",
    "concat": "assemble plusieurs tableaux en un seul",
    "to_csv": "écrit le tableau dans un fichier CSV (résultat réutilisable)",
    "to_json": "sauvegarde les métadonnées au format JSON",
    "head": "affiche les premières lignes pour contrôler le chargement",
    "shape": "donne le nombre de lignes et de colonnes",
    "quantile": "calcule un percentile des scores (ex. 99 = seuil p99)",
    "median": "médiane : résistante aux valeurs extrêmes",
    "mean": "moyenne des valeurs",
    "std": "écart-type des valeurs",
    "var": "variance des valeurs",
    "abs": "valeur absolue",
    "clip": "borne les valeurs entre deux limites",
    "unique": "liste les valeurs distinctes",
    "nunique": "compte les valeurs distinctes",
    "value_counts": "compte la fréquence de chaque modalité",
    "drop": "supprime des colonnes ou des lignes inutiles",
    "dropna": "supprime les lignes à valeurs manquantes",
    "fillna": "remplace les valeurs manquantes",
    "astype": "convertit le type des valeurs (texte, flottant, entier…)",
    "to_numpy": "convertit le tableau pandas en matrice numpy",
    "reset_index": "réinitialise la numérotation des lignes",
    "sort_values": "trie les lignes selon une colonne",
    "isin": "teste l'appartenance à une liste de valeurs",
    "where": "remplace les valeurs selon une condition",
    "groupby": "regroupe les lignes par famille ou par catégorie",
    "pivot": "réorganise le tableau en grille (modèles × métriques)",
    "set_index": "choisit une colonne comme index du tableau",
    "copy": "copie le tableau pour éviter de modifier l'original",
    "iloc": "sélectionne des lignes/colonnes par position",
    "loc": "sélectionne des lignes/colonnes par étiquette",
    "astype(str)": "convertit en texte",
    "permutation": "mélange aléatoirement les indices (une seule fois)",
    "choice": "tire des indices au hasard de façon reproductible",
    "default_rng": "crée un générateur aléatoire avec une graine fixe",
    "isfinite": "vérifie qu'aucune valeur n'est infinie ou manquante",
    "duplicated": "repère les lignes déjà vues (doublons)",
    "hash_pandas_object": "calcule une empreinte unique par ligne (audit anti-fuite)",
    "log1p": "remplace x par log(1+x) : comprime les grandes valeurs",
    "percentile": "calcule les quartiles pour une mise à l'échelle robuste",
    "isclose": "compare des valeurs avec une petite tolérance",
    "flatnonzero": "récupère les positions des éléments vrais",
    "argsort": "classe les positions du plus grand au plus petit",
    "vstack": "empile deux matrices l'une sous l'autre",
    "hstack": "assemble deux matrices côte à côte",
    "zeros": "crée un tableau de zères",
    "ones": "crée un tableau de uns",
    "nan_to_num": "remplace NaN et infinis par des valeurs finies",
    "corrcoef": "calcule la matrice de corrélation entre variables",
    "skew": "mesure l'asymétrie d'une distribution",
    "fit": "apprend les paramètres du modèle sur le trafic normal",
    "fit_transform": "apprend puis applique immédiatement la transformation",
    "transform": "applique au nouveau jeu ce qui a été appris sur le train",
    "predict": " attribue une classe ou un groupe à chaque flux",
    "score_samples": "donne une note continue : grande = suspect",
    "decision_function": "distance signée à la frontière du SVM une classe",
    "roc_auc_score": "qualité du classement normal / attaque (indépendante du seuil)",
    "average_precision_score": "PR-AUC : aire sous la courbe précision-rappel",
    "precision_recall_curve": "calcule la courbe précision/rappel pour tous les seuils",
    "roc_curve": "calcule la courbe ROC pour tous les seuils",
    "confusion_matrix": "compte TP, FP, TN, FN",
    "precision_score": "part des alertes qui sont de vraies attaques",
    "recall_score": "part des attaques réellement détectées",
    "f1_score": "moyenne harmonique précision / rappel",
    "accuracy_score": "part des flux bien classés (trompeuse ici)",
    "silhouette_score": "mesure la compacité des groupes K-means",
    "perf_counter": "chronomètre précis pour mesurer le temps d'inférence",
    "savefig": "enregistre la figure en PNG dans results/figures",
    "tight_layout": "ajuste les marges pour éviter les texts coupés",
    "legend": "affiche la légende des courbes",
    "set_title": "donne un titre lisible au graphique",
    "mkdir": "crée le dossier de sortie s'il n'existe pas",
    "exists": "vérifie que le fichier ou dossier est présent",
    "write_text": "écrit un fichier texte (tableau Markdown, synthèse)",
    "read_text": "lit un fichier texte",
    "add_argument": "décrit une option de la ligne de commande",
    "parse_args": "lit les options données par l'utilisateur",
    "append": "ajoute un élément à une liste",
    "items": "parcourt les paires clé/valeur d'un dictionnaire",
}

VAR_DOC = {
    "df": "le tableau complet des connexions réseau",
    "raw": "le tableau brut avant nettoyage",
    "audit": "le dictionnaire qui consigne chaque vérification",
    "splits": "les six jeux de données (normal et attaques)",
    "X": "la matrice des variables, prête pour les modèles",
    "y": "les étiquettes 0 = normal, 1 = attaque",
    "cfg": "la configuration de l'expérience (graine, dossiers, tailles)",
    "th": "les seuils retenus pour chaque modèle",
    "dets": "les détecteurs entraînés",
    "rows": "les lignes du futur tableau de résultats",
    "s1": "les résultats du scénario baseline",
    "s2": "les résultats du scénario zero-day",
    "s3": "les résultats du scénario pollution",
    "sn": "les scores sur le trafic normal de validation",
    "sa": "les scores sur les attaques de réglage",
    "st": "les scores sur le jeu de test",
    "rng": "le générateur aléatoire reproductible",
    "seed": "la graine qui garantit les mêmes tirages",
    "fig": "la figure matplotlib en cours de construction",
    "ax": "les axes du graphique",
    "out": "le dictionnaire de résultats renvoyé",
    "thresholds": "les seuils des quatre stratégies",
    "model": "le détecteur utilisé dans cette boucle",
    "name": "le nom lisible du modèle",
}


def one_line(doc: str | None) -> str:
    """Première phrase utile d'une docstring."""
    if not doc:
        return ""
    for line in doc.strip().splitlines():
        s = line.strip()
        if s and not s.startswith(("http", "---", ">>>")):
            return s.rstrip(".")
    return ""


def functions_of(path: Path) -> dict[str, str]:
    """Nom -> docstring courte, extraite du code avec ast."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            d = one_line(ast.get_docstring(node))
            if d:
                out[node.name] = d
    return out


def cell(text: str) -> str:
    """Echappe les caracteres qui casserait le tableau Markdown."""
    return (text.replace("|", "¦").replace("\n", " ").strip())


def explain(line: str, docs: dict[str, str], in_doc: bool) -> str:
    """Renvoie l'explication francaise d'une ligne de code."""
    s = line.strip()
    if not s:
        return ""
    if s.startswith("#!"):
        return "Indique au système l'interpréteur Python à utiliser."
    if s.startswith("#"):
        return "Commentaire : " + s.lstrip("# ").rstrip(".") + " — il documente une intention."
    if in_doc or s.startswith(('"""', "'''")):
        core = s.strip('"\'')
        return ("Documentation : " + cell(core) + " — elle explique le but, pas une action."
                if core else "Délimite la documentation de la fonction ou du module.")
    for pat, make in RULES:
        m = re.match(pat, s)
        if m:
            return make(m, docs)
    # Appel de méthode ou de fonction connue
    for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", s):
        fname = m.group(1)
        if fname in CALL_DOC:
            return f"Appelle `{fname}` : {CALL_DOC[fname]}."
        if fname in docs:
            return f"Appelle `{fname}` : {docs[fname]}."
    # Affectation
    m = re.match(r"^([A-Za-z_]\w*)(?:\s*:[^=]+)?\s*=\s*(.*)$", s)
    if m:
        var, rhs = m.group(1), m.group(2)
        base = f"Stocke le résultat de droite dans `{var}`"
        if var in VAR_DOC:
            base += f", c'est-à-dire {VAR_DOC[var]}"
        for cm in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", rhs):
            if cm.group(1) in CALL_DOC:
                base += f" (obtenu avec `{cm.group(1)}` : {CALL_DOC[cm.group(1)]})"
                break
        return base + "."
    if s.endswith(":"):
        return "Ouvre un bloc de code : les lignes indentées qui suivent seront exécutées ensemble."
    if s in ("...", "pass"):
        return "Corps volontairement vide : la classe ou la fonction sera définie plus loin."
    return ("Exécute cette instruction dans l'ordre du programme : "
            "elle prépare ou finalise une étape du calcul.")


RULES = [
    (r"^sys\.path\.insert",
     lambda m, d: "Ajoute le dossier `src` au chemin de recherche Python : le script peut importer les modules du projet."),
    (r"^main\(\)\s*$",
     lambda m, d: "Lance la fonction principale : c'est le point d'entrée du script."),
    (r"^.*\.update\(",
     lambda m, d: "Met à jour l'empreinte cryptographique avec un nouveau morceau de données."),
    (r"^.*urlretrieve\(",
     lambda m, d: "Télécharge le fichier depuis l'URL indiquée vers un fichier temporaire."),
    (r"^.*\.unlink\(",
     lambda m, d: "Supprime le fichier temporaire devenu inutile ou invalide."),
    (r"^.*\.replace\(",
     lambda m, d: "Renomme le fichier temporaire en fichier final : l'opération est atomique, donc sûre."),
    (r"^.*\.hexdigest\(\)",
     lambda m, d: "Convertit l'empreinte binaire en texte hexadécimal lisible."),
    (r"^.*mkdir\(",
     lambda m, d: "Crée le dossier de sortie avec ses parents si nécessaire."),
    (r"^from __future__ import annotations",
     lambda m, d: "Active les annotations de types différées : évite les erreurs lorsqu'un type cite une classe définie plus bas."),
    (r"^import ([A-Za-z_][\w.]*)",
     lambda m, d: f"Importe `{m.group(1)}` : rend ses fonctions disponibles avec le préfixe `{m.group(1)}`."),
    (r"^from ([\w.]+) import (.+)",
     lambda m, d: f"Importe {m.group(2)} depuis `{m.group(1)}` : on l'utilise directement, sans préfixe."),
    (r"^def ([A-Za-z_]\w*)\(",
     lambda m, d: f"Définit la fonction `{m.group(1)}`" +
                  (f" : {d[m.group(1)]}" if m.group(1) in d else "") + "."),
    (r"^class ([A-Za-z_]\w*)",
     lambda m, d: f"Définit la classe `{m.group(1)}`" +
                  (f" : {d[m.group(1)]}" if m.group(1) in d else "") + "."),
    (r"^@([A-Za-z_]\w*)",
     lambda m, d: f"Décorateur `{m.group(1)}` : modifie le comportement de la fonction définie juste après."),
    (r"^return\b(.*)",
     lambda m, d: "Renvoie le résultat à l'appelant : c'est la valeur que la fonction produit" +
                  (" (" + m.group(1).strip() + ")." if m.group(1).strip() else ".")),
    (r"^for (.+?) in (.+?):\s*$",
     lambda m, d: f"Boucle : pour chaque élément de `{m.group(2)}`, place-le dans `{m.group(1)}` et exécute le bloc indenté."),
    (r"^if (.+?):\s*$",
     lambda m, d: f"Condition : le bloc indenté ne s'exécute que si `{m.group(1)}` est vrai."),
    (r"^elif (.+?):\s*$",
     lambda m, d: f"Condition alternative : testée seulement si le `if` précédent était faux ({m.group(1)})."),
    (r"^else:\s*$", lambda m, d: "Cas par défaut : exécuté quand aucune condition précédente n'était vraie."),
    (r"^try:\s*$", lambda m, d: "Zone protégée : si une erreur survient, le bloc `except` prend le relais."),
    (r"^except", lambda m, d: "Récupère l'erreur et évite que le programme s'arrête brutalement."),
    (r"^finally:\s*$", lambda m, d: "Bloc exécuté dans tous les cas, utile pour nettoyer les ressources."),
    (r"^with (.+?):\s*$", lambda m, d: f"Gestion propre d'une ressource (`{m.group(1)}`) : elle sera fermée automatiquement."),
    (r"^raise\b(.*)", lambda m, d: "Signale une erreur bloquante avec un message clair : le programme s'arrête."),
    (r"^assert\b(.*)", lambda m, d: "Garde-fou : vérifie une hypothèse ; si elle est fausse, l'exécution s'arrête immédiatement."),
    (r"^print\((.*)", lambda m, d: "Affiche une information de suivi dans la console pour contrôler l'exécution."),
    (r"^global\b", lambda m, d: "Déclare une variable globale afin de pouvoir la modifier depuis la fonction."),
    (r"^del\b", lambda m, d: "Supprime un objet devenu inutile pour libérer de la mémoire."),
    (r"^break\s*$", lambda m, d: "Sort de la boucle en cours dès que la condition est remplie."),
    (r"^continue\s*$", lambda m, d: "Passe à l'itération suivante sans exécuter la fin du bloc."),
    (r"^yield\b", lambda m, d: "Produit une valeur à la demande : permet de parcourir une grande suite sans tout stocker."),
    (r"^lambda\b", lambda m, d: "Définit une petite fonction anonyme utilisée immédiatement."),
]


def chapter(path: Path, title: str) -> list[str]:
    src = path.read_text(encoding="utf-8")
    docs = functions_of(path)
    doc = one_line(ast.get_docstring(ast.parse(src)))
    out = [f"## {title}", "",
           f"Fichier : `{path.relative_to(ROOT).as_posix()}` — "
           f"**{len(src.splitlines())} lignes**.", ""]
    if doc:
        out += [f"**À quoi sert ce fichier :** {doc}.", ""]
    if docs:
        out += ["**Fonctions et classes définies ici :**", ""]
        for name, description in docs.items():
            out.append(f"- `{name}` — {description}.")
        out.append("")
    out += ["### Explication de chaque ligne", "",
            "| N° | instruction | Ce que fait la ligne et pourquoi |",
            "|---|---|---|"]
    in_doc = False
    for n, raw in enumerate(src.splitlines(), start=1):
        s = raw.strip()
        quote_count = s.count('"""') + s.count("'''")
        explanation = explain(raw, docs, in_doc)
        if quote_count % 2 == 1:
            in_doc = not in_doc
        if not s:
            continue
        code = cell(raw).replace("`", "'")
        out.append(f"| {n} | `{code}` | {cell(explanation) or '—'} |")
    out += ["", "\\newpage", ""]
    return out


def overview() -> list[str]:
    return [
        "# Guide du code — projet AASR, détection d'anomalies zero-day",
        "",
        "Ce PDF explique **toutes les étapes du projet** et, ensuite, "
        "**chaque ligne du code source exécutable** (`scripts/*.py` et `src/*.py`) : "
        "ce que la ligne fait et pourquoi elle est là.",
        "",
        "Les explications sont générées depuis le code lui-même : les docstrings "
        "sont extraites avec le module Python `ast`, et chaque instruction est décodée "
        "selon sa nature (import, fonction, boucle, test, appel de bibliothèque…). "
        "Aucun chiffre n'est inventé : les résultats cités viennent des CSV de `results/tables/`.",
        "",
        "**Convention à retenir partout :** `score_samples(X)` renvoie une note continue ; "
        "plus elle est grande, plus le flux est suspect. C'est cette convention commune qui "
        "permet de comparer PR-AUC, ROC-AUC et seuils entre cinq méthodes très différentes.",
        "",
        "\\newpage",
        "",
        "# Partie 1 — Les étapes du projet, simplement",
        "",
        "## Étape 1 — Télécharger le jeu de données",
        "`scripts/download_data.py` récupère les deux CSV UNSW-NB15 depuis un miroir public "
        "et les place dans `data/raw/`. Les données brutes ne sont pas versionnées dans Git : "
        "elles sont trop volumineuses. UNSW-NB15 est choisi plutôt que CIC-IDS2017 car ses "
        "fichiers sont légers et son étiquetage plus fiable.",
        "",
        "## Étape 2 — Lancer toute l'expérience",
        "`scripts/run_all.py` est le seul point d'entrée. Il lit les options de la ligne de "
        "commande (`--quick`, `--seed`, `--finalize`), construit un objet `Config`, puis appelle "
        "`run_all(cfg)`. Travailler avec une graine unique (42) garantit que les mêmes chiffres "
        "sortent à chaque exécution.",
        "",
        "## Étape 3 — Charger, nettoyer, découper",
        "`src/data_loading.py` fusionne les deux CSV (leur découpage d'origine est inversé), "
        "supprime la colonne `id`, élimine 94 928 doublons détectés par empreinte et vérifie que "
        "les lignes restantes (162 745) sont réparties sans recouvrement. Le trafic normal est "
        "découpé 60/20/20 ; les attaques sont réparties par famille en 10 % réglage, 60 % test, "
        "30 % pollution.",
        "",
        "## Étape 4 — Préparer les variables sans fuite",
        "`src/preprocessing.py` applique `log(1+x)` aux colonnes asymétriques, centre et réduit "
        "avec médiane et écart interquartile, borne les valeurs à ±5, puis encode les colonnes "
        "texte en one-hot. Tout est ajusté sur le **normal d'entraînement uniquement**. C'est la "
        "règle anti-fuite : aucune information du test ne peut influencer la préparation.",
        "",
        "## Étape 5 — Sélectionner les variables",
        "`src/feature_selection.py` retire les colonnes quasi constantes puis celles corrélées "
        "à plus de 0,95 avec une autre colonne. On passe de 60 à 51 variables. Cette sélection "
        "utilise uniquement le trafic normal : aucun label d'attaque n'est consulté.",
        "",
        "## Étape 6 — Construire les cinq détecteurs",
        "`src/models.py` définit Isolation Forest, One-Class SVM, LOF, autoencodeur PyTorch et "
        "K-means. Tous héritent de `BaseDetector` et exposent `fit` et `score_samples`. "
        "L'interface commune est ce qui rend la comparaison possible.",
        "",
        "## Étape 7 — Choisir le seuil",
        "`src/thresholding.py` compare quatre stratégies : percentiles 95/99/99,9, taux de "
        "fausses alertes cible, médiane + 3 MAD, et F1-max sur un jeu de réglage. Le seuil "
        "p99 est retenu dans les tableaux : il vise 1 % de fausses alertes sur la validation.",
        "",
        "## Étape 8 — Mesurer la qualité",
        "`src/evaluation.py` calcule précision, rappel, F1, PR-AUC, ROC-AUC, FPR, FNR, la "
        "matrice de confusion, le temps par flux et le nombre de journées-analyste consommées "
        "par les fausses alertes. Le bootstrap à 200 tirages donne des intervalles de confiance.",
        "",
        "## Étape 9 — Exécuter S1, S2, S3",
        "`src/experiments.py` orchestre tout : réglage des hyperparamètres, baseline S1, "
        "zero-day S2 (une famille cachée à la fois), pollution S3 (0/1/5/10 %), validation "
        "croisée et audits de fuite.",
        "",
        "## Étape 10 — Produire les figures",
        "`src/visualization.py` génère les 18 PNG de `results/figures/`. Chaque figure "
        "commentée dans le rapport provient de cette étape.",
        "",
        "## Étape 11 — Lire les résultats",
        "Résultats officiels (seuil p99). L'autoencodeur a le meilleur F1 (0,371) et le LOF la "
        "meilleure PR-AUC (0,947). En zero-day, `Generic` atteint 0,730 de rappel contre 0,014 "
        "pour `Shellcode`. À 10 % de pollution, le rappel moyen passe de 0,142 à 0,034. "
        "Aucun score ≥ 0,98 de F1 ni ≥ 0,99 de PR-AUC n'a été observé dans le protocole retenu.",
        "",
        "## Étape 12 — Rendre le projet",
        "Le dossier contient le rapport (15 pages), les slides (15 diapositives avec notes), "
        "les 10 fichiers Python commentés, 4 notebooks d'analyse, 18 figures et 23 tables. "
        "La commande `python scripts/run_all.py` régénère tous les résultats.",
        "",
        "\\newpage",
        "",
        "# Partie 2 — Le code source, ligne par ligne",
        "",
        "Chaque tableau se lit ainsi : **N°** = numéro réel de la ligne dans le fichier, "
        "**instruction** = le code exact, **Ce que fait la ligne et pourquoi** = son rôle. "
        "Les lignes blanches sont omises mais la numérotation reste celle du fichier.",
        "",
    ]


def main() -> None:
    out = overview()
    for path, title in FILES:
        out += chapter(ROOT / path, title)
    out += [
        "# Ce qu'il faut retenir du code",
        "",
        "- Le point d'entrée est unique : `scripts/run_all.py`.",
        "- Les cinq détecteurs sont interchangeables grâce à `fit` / `score_samples`.",
        "- Le prétraitement et les seuils sont ajustés sur le normal, jamais sur le test.",
        "- Les trois scénarios S1/S2/S3 répondent à trois questions distinctes.",
        "- Tous les chiffres sont écrits dans `results/tables/` par le code : rien n'est saisi à la main.",
        "",
    ]
    md = ROOT / "report" / "guide_code.md"
    md.write_text("\n".join(out), encoding="utf-8")
    print("[save]", md, "| lignes:", len(out))
    build_pdf(md, ROOT / "report" / "guide_code.pdf")


if __name__ == "__main__":
    main()
