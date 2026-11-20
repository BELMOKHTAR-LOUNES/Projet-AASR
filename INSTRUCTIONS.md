# Le projet, simplement

## 1. Le but

On veut détecter des **attaques informatiques jamais vues** dans du trafic réseau.

L'idée est simple : on apprend à la machine à reconnaître le **trafic normal**, et tout ce qui ne lui ressemble pas est signalé comme suspect.

> On n'apprend donc **pas** sur des attaques connues. C'est pour ça qu'on appelle ça du *zero-day* (« jour zéro »).

## 2. Ce que tu dois rendre à la prof

| À rendre | Où le trouver |
|---|---|
| Un rapport de 10 à 15 pages | `report/rapport.pdf` |
| Un support de soutenance (15 diapos avec le texte à dire) | `slides/soutenance.pptx` |
| Un dossier Git propre | tout le dépôt |
| Le code qui tourne | `src/`, `scripts/`, `notebooks/` |

Le rapport existe aussi en texte modifiable : `report/rapport.md`.

Les **14 étapes détaillées**, avec « ce qu'on fait / comment / pourquoi / si on ne le fait pas / preuve », sont dans `report/etapes_projet_detaillees.pdf` (16 pages).

Pour comprendre **chaque ligne de code** (ce qu'elle fait et pourquoi), ouvre `report/guide_code.pdf` : il explique les 12 étapes puis les 1 583 lignes du code source, une par une.

## 3. Les 5 méthodes à comparer

Ce sont 5 façons différentes de dire « cette connexion est bizarre » :

1. **Isolation Forest** — coupe les données au hasard ; une anomalie est facile à isoler.
2. **One-Class SVM** — trace une bulle autour du normal ; ce qui est dehors est suspect.
3. **LOF** — regarde les voisins ; une anomalie est dans un quartier vide.
4. **Autoencodeur** — copie le trafic normal ; une attaque est mal copiée.
5. **K-means** — range le trafic en groupes ; une attaque est loin de son groupe.

Elles sont toutes testées **sur les mêmes données**, avec les **mêmes notes**.

## 4. Les 3 tests à faire

| Test | Question posée |
|---|---|
| **S1** | Est-ce que ça marche en conditions normales ? |
| **S2** | Est-ce que ça détecte une famille d'attaque qu'on n'a jamais vue ? |
| **S3** | Est-ce que ça casse si des attaques se sont glissées dans l'entraînement ? |

Pour S3, on ajoute 0 %, 1 %, 5 % puis 10 % d'attaques dans le trafic normal.

## 5. Les 3 règles à ne pas oublier

1. **Pas de triche** : le test ne doit jamais servir à régler les modèles ou les seuils. On vérifie avec un audit des doublons.
2. **Pas de chiffres inventés** : tous les résultats viennent d'un vrai lancement du code.
3. **Citer ses sources** : dataset, articles, documentations (liste dans le rapport).

## 6. Ce que la prof regarde surtout

- Les 5 méthodes sont-elles bien comparées ?
- Les 3 tests sont-ils faits ?
- Les faux positifs sont-ils discutés ? (c'est le vrai problème en sécurité)
- Le rapport fait-il bien 10 à 15 pages ?
- Le dépôt est-il propre et reproductible ?

## 7. Pour tout lancer

```bash
python scripts/download_data.py   # télécharge les données une fois
python scripts/run_all.py         # refait toutes les expériences
```

Ensuite, ouvre `report/rapport.pdf` pour lire les résultats.

## 8. Ce que tu dois pouvoir dire à l'oral

- Le modèle le meilleur est l'**autoencodeur** (F1 = 0,371) ; le LOF a la meilleure PR-AUC (0,947).
- On détecte bien `Generic`, mais presque pas `Shellcode`.
- À 10 % de pollution, le rappel passe de 0,142 à 0,034.
- Ce n'est pas parfait : à 1 % de fausses alertes, on rate encore beaucoup d'attaques. C'est le compromis du projet.
