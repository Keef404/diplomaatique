import json
import re
import sqlite3
from pathlib import Path
from datetime import datetime

DATABASE         = Path(__file__).resolve().parent.parent / "diplomaatique_database.db"
DOSSIER_VERIFIED = Path(__file__).resolve().parent.parent / "Verified"

DEPT_TO_PREFECTURE = {
    "01": "Ain", "02": "Aisne", "03": "Allier", "04": "Alpes-de-Haute-Provence",
    "05": "Hautes-Alpes", "06": "Alpes-Maritimes", "07": "Ardèche", "08": "Ardennes",
    "09": "Ariège", "10": "Aube", "11": "Aude", "12": "Aveyron",
    "13": "Bouches-du-Rhône", "14": "Calvados", "15": "Cantal", "16": "Charente",
    "17": "Charente-Maritime", "18": "Cher", "19": "Corrèze",
    "2a": "Corse-du-Sud", "2b": "Haute-Corse",
    "21": "Côte-d'Or", "22": "Côtes-d'Armor", "23": "Creuse", "24": "Dordogne",
    "25": "Doubs", "26": "Drôme", "27": "Eure", "28": "Eure-et-Loir",
    "29": "Finistère", "30": "Gard", "31": "Haute-Garonne", "32": "Gers",
    "33": "Gironde", "34": "Hérault", "35": "Ille-et-Vilaine", "36": "Indre",
    "37": "Indre-et-Loire", "38": "Isère", "39": "Jura", "40": "Landes",
    "41": "Loir-et-Cher", "42": "Loire", "43": "Haute-Loire", "44": "Loire-Atlantique",
    "45": "Loiret", "46": "Lot", "47": "Lot-et-Garonne", "48": "Lozère",
    "49": "Maine-et-Loire", "50": "Manche", "51": "Marne", "52": "Haute-Marne",
    "53": "Mayenne", "54": "Meurthe-et-Moselle", "55": "Meuse", "56": "Morbihan",
    "57": "Moselle", "58": "Nièvre", "59": "Nord", "60": "Oise", "61": "Orne",
    "62": "Pas-de-Calais", "63": "Puy-de-Dôme", "64": "Pyrénées-Atlantiques",
    "65": "Hautes-Pyrénées", "66": "Pyrénées-Orientales", "67": "Bas-Rhin",
    "68": "Haut-Rhin", "69": "Rhône", "70": "Haute-Saône", "71": "Saône-et-Loire",
    "72": "Sarthe", "73": "Savoie", "74": "Haute-Savoie", "75": "Paris",
    "76": "Seine-Maritime", "77": "Seine-et-Marne", "78": "Yvelines",
    "79": "Deux-Sèvres", "80": "Somme", "81": "Tarn", "82": "Tarn-et-Garonne",
    "83": "Var", "84": "Vaucluse", "85": "Vendée", "86": "Vienne",
    "87": "Haute-Vienne", "88": "Vosges", "89": "Yonne", "90": "Territoire de Belfort",
    "91": "Essonne", "92": "Hauts-de-Seine", "93": "Seine-Saint-Denis",
    "94": "Val-de-Marne", "95": "Val-d'Oise",
    "971": "Guadeloupe", "972": "Martinique", "973": "Guyane",
    "974": "La Réunion", "976": "Mayotte",
}

# Formats de date 
DATE_FORMATS = [
    "%Y-%m-%d",     # 2025-04-08  (ISO, le plus commun)
    "%d/%m/%Y",     # 08/04/2025
    "%d-%m-%Y",     # 08-04-2025
    "%Y/%m/%d",     # 2025/04/08
    "%d %B %Y",     # 08 avril 2025  (FR)
    "%Y-%m-%dT%H:%M:%S%z",  # ISO datetime avec timezone
    "%Y-%m-%dT%H:%M:%S",    # ISO datetime sans timezone
]


def _normaliser_date(valeur) -> str | None:
    """Convertit n'importe quel format de date en YYYY-MM-DD. Retourne None si échec."""
    if not valeur:
        return None
    s = str(valeur).strip()
    # Coupe la partie temps si présente (ex: "2025-04-08T12:00:00+00:00")
    s_court = s[:10]
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s_court if len(fmt) <= 10 else s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    # Dernier recours : regex pour extraire YYYY
    m = re.search(r'(\d{4})', s)
    return f"{m.group(1)}-01-01" if m else None


def _lire_json_robuste(fichier: Path) -> dict:
    raw = fichier.read_bytes().decode("utf-8", errors="replace")
    raw = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', raw)
    return json.loads(raw)


def _get_dept(fichier: Path, data: dict) -> str:
    for part in reversed(fichier.parts):
        if part.lower().startswith("pref"):
            return part[4:]
    name = data.get("name", "")
    m = re.match(r'recueil-(\w+)-', name)
    return m.group(1) if m else ""


def _get_prefecture(dept: str) -> str:
    dept_norm = dept.zfill(2)
    return (
        DEPT_TO_PREFECTURE.get(dept_norm)
        or DEPT_TO_PREFECTURE.get(dept.lower())
        or f"Département {dept_norm}"
    )


def _insert_arrete(cursor, data: dict, fichier: Path):
    dept       = _get_dept(fichier, data)
    prefecture = _get_prefecture(dept) if dept else None

    id_raa = data.get("id") or data.get("id_raa") or data.get("name") or fichier.stem
    date   = _normaliser_date(data.get("date") or data.get("dateArrete"))
    titre  = data.get("titre") or data.get("name") or fichier.stem

    chemin_pdf = (
        data.get("url") or data.get("sourcePDF")
        or data.get("cheminPDF") or data.get("source") or ""
    )

    champs_texte  = ["visas", "sur", "considerant", "dispositif", "articles", "autre"]
    texte_complet = " ".join(str(data.get(c, "")) for c in champs_texte if data.get(c))
    if not texte_complet:
        texte_complet = titre

    cursor.execute("""
        INSERT OR REPLACE INTO Arretes
            (id_raa, prefecture, date, titre, cheminPDF, texte_complet)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (id_raa, prefecture, date, titre, chemin_pdf, texte_complet))


def import_all_json():
    fichiers = list(DOSSIER_VERIFIED.rglob("*.json"))
    if not fichiers:
        print(f"Aucun fichier JSON trouvé dans : {DOSSIER_VERIFIED}")
        return

    print(f"{len(fichiers)} fichier(s) JSON trouvé(s).")
    try:
        conn   = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        ok = erreurs = 0

        for fichier in fichiers:
            try:
                data = _lire_json_robuste(fichier)
                _insert_arrete(cursor, data, fichier)
                ok += 1
            except Exception as e:
                print(f"  ✗ {fichier.name} : {e}")
                erreurs += 1

        conn.commit()
        print(f"Import terminé — {ok} succès, {erreurs} erreur(s).")
    except sqlite3.Error as e:
        print(f"Erreur SQLite : {e}")
    finally:
        conn.close()


def import_one_json(nom_fichier: str):
    fichiers = list(DOSSIER_VERIFIED.rglob(nom_fichier))
    if not fichiers:
        print(f"Fichier introuvable : {nom_fichier}")
        return
    fichier = fichiers[0]
    try:
        conn   = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        data   = _lire_json_robuste(fichier)
        _insert_arrete(cursor, data, fichier)
        conn.commit()
        print(f"Importé : {fichier.name}")
    except Exception as e:
        print(f"Erreur : {e}")
    finally:
        conn.close()