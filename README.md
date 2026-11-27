# diplomAAtique

Transforme les recueils des actes administratifs (RAA) des préfectures, au format texte issu de l'OCR, en arrêtés structurés en JSON, puis les rend consultables dans une petite application de recherche.

> **English summary.** Python pipeline that splits French prefectural gazettes (OCR text) into individual orders, extracts structured fields (summary, title page, legal references, articles, appendices, appeal procedures) with regular expressions, stores them in SQLite and exposes a Flask search interface. Team university project built on the output of Attrap.

## Contexte

SAÉ 4.01, BUT Informatique 2e année, IUT de Créteil-Vitry (UPEC), 2026.

Le projet exploite les fichiers produits par [Attrap](https://git.laquadrature.net/la-quadrature-du-net/Attrap), logiciel libre de La Quadrature du Net (licence CeCILL 2.1), qui collecte les RAA. Le code d'Attrap n'est pas inclus dans ce dépôt.

## Ma contribution

13 commits hors fusions dans le dépôt de l'équipe. D'après cet historique :

- **découpage des recueils** : isolation du texte de chaque arrêté par blocs pour éviter les doublons ;
- **extraction d'informations** : lieu (« Fait à »), signataire, numéro de dossier par expression régulière ;
- **structuration** : visas mis en forme en objets JSON ;
- **sommaire** (`extractors/summary.py`) : pagination convertie en entiers et ajout de la page de fin ; environ deux tiers des lignes de ce fichier dans la version publiée me sont attribuées par `git blame` (97 sur 147) ;
- **fiabilité** : prise en charge des encodages UTF-8 et latin-1 ;
- ajout de données de préfectures et fusions de branches.

L'équipe a ensuite repris et fait évoluer une partie de ce travail.

## Équipe

D'après l'historique git : Idriss Haroussi, aurore, Tmyaa, Rayane R, Amina, Nadhifat et Enock Kuevi (kuevi / Keef404).

## Stack

Python (expressions régulières, argparse), SQLite, Flask, HTML/JavaScript.

## Architecture

```
RAA (texte OCR) + métadonnées Attrap (JSON)
        |
diplomaatique.py  ->  extractors/   (sommaire, pages de titre, visas et articles,
        |                            annexes, voies de recours, métadonnées)
        v
un fichier JSON par arrêté
        |
BD/Script/  (création et import SQLite)  ->  BD/app.py  (recherche, filtres, export, statistiques)
```

`arrete_separate.py`, `Arrete_sep_full.py` et `cleaner.py` sont des scripts antérieurs. `NOTES_ORIGINALES.txt` et `BD/bd.txt` sont les notes de l'équipe.

## Lancement

```bash
pip install -r requirements.txt
python diplomaatique.py chemin/raa.txt chemin/metadonnees.json --output sortie
```

Pour la recherche : placez les fichiers JSON vérifiés dans `BD/Verified/`, puis

```bash
python BD/Script/main.py
python BD/app.py
```

L'application écoute sur http://127.0.0.1:5000 (mode debug, usage local).

## Données

Aucun RAA, résultat d'extraction ni base de données n'est publié : ces documents administratifs peuvent contenir des données personnelles.

## Droits

Projet réalisé en équipe dans le cadre d'une formation, publié avec l'accord des coéquipiers. Aucune licence n'est accordée : les droits restent à ses auteurs. Pour toute réutilisation, contactez-les.

## Contact

Enock KUEVI : enock.kuevi@gmail.com
