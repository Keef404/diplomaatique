import re
from typing import Optional, Dict
from datetime import datetime

# Months mapping
MONTHS = {
    "JANVIER": "01", "FÉVRIER": "02", "FEVRIER": "02", "MARS": "03",
    "AVRIL": "04", "MAI": "05", "JUIN": "06", "JUILLET": "07",
    "AOÛT": "08", "AOUT": "08", "SEPTEMBRE": "09", "OCTOBRE": "10",
    "NOVEMBRE": "11", "DÉCEMBRE": "12", "DECEMBRE": "12"
}

# Department list
PREFECTURES: Dict[str, str] = {
    "01": "Ain", "02": "Aisne", "03": "Allier", "04": "Alpes‑de‑Haute‑Provence",
    "05": "Hautes‑Alpes", "06": "Alpes‑Maritimes", "07": "Ardèche", "08": "Ardennes",
    "09": "Ariège", "10": "Aube", "11": "Aude", "12": "Aveyron", "13": "Bouches‑du‑Rhône",
    "14": "Calvados", "15": "Cantal", "16": "Charente", "17": "Charente‑Maritime",
    "18": "Cher", "19": "Corrèze", "2A": "Corse‑du‑Sud", "2B": "Haute‑Corse",
    "21": "Côte‑d'Or", "22": "Côtes‑d'Armor", "23": "Creuse", "24": "Dordogne",
    "25": "Doubs", "26": "Drôme", "27": "Eure", "28": "Eure‑et‑Loir", "29": "Finistère",
    "30": "Gard", "31": "Haute‑Garonne", "32": "Gers", "33": "Gironde",
    "34": "Hérault", "35": "Ille‑et‑Vilaine", "36": "Indre", "37": "Indre‑et‑Loire",
    "38": "Isère", "39": "Jura", "40": "Landes", "41": "Loir‑et‑Cher",
    "42": "Loire", "43": "Haute‑Loire", "44": "Loire‑Atlantique", "45": "Loiret",
    "46": "Lot", "47": "Lot‑et‑Garonne", "48": "Lozère", "49": "Maine‑et‑Loire",
    "50": "Manche", "51": "Marne", "52": "Haute‑Marne", "53": "Mayenne",
    "54": "Meurthe‑et‑Moselle", "55": "Meuse", "56": "Morbihan", "57": "Moselle",
    "58": "Nièvre", "59": "Nord", "60": "Oise", "61": "Orne", "62": "Pas‑de‑Calais",
    "63": "Puy‑de‑Dôme", "64": "Pyrénées‑Atlantiques", "65": "Hautes‑Pyrénées",
    "66": "Pyrénées‑Orientales", "67": "Bas‑Rhin", "68": "Haut‑Rhin", "69": "Rhône",
    "70": "Haute‑Saône", "71": "Saône‑et‑Loire", "72": "Sarthe", "73": "Savoie",
    "74": "Haute‑Savoie", "75": "Paris", "76": "Seine‑Maritime", "77": "Seine‑et‑Marne",
    "78": "Yvelines", "79": "Deux‑Sèvres", "80": "Somme", "81": "Tarn",
    "82": "Tarn‑et‑Garonne", "83": "Var", "84": "Vaucluse", "85": "Vendée",
    "86": "Vienne", "87": "Haute‑Vienne", "88": "Vosges", "89": "Yonne",
    "90": "Territoire de Belfort", "91": "Essonne", "92": "Hauts‑de‑Seine",
    "93": "Seine‑Saint‑Denis", "94": "Val‑de‑Marne", "95": "Val‑d'Oise", "976": "Mayotte"
}

def _dept_code_from_url(url: str) -> Optional[str]:
    """Tente d'inférer le code département depuis l'URL de la préfecture."""
    _URL_DEPT_MAP = {
        "hauts-de-seine": "92", "val-de-marne": "94", "val-d-oise": "95",
        "seine-saint-denis": "93", "seine-et-marne": "77", "yvelines": "78",
        "essonne": "91", "ain.gouv": "01", "aisne.gouv": "02",
        "allier.gouv": "03", "calvados.gouv": "14", "paris.gouv": "75",
        "nord.gouv": "59", "gironde.gouv": "33", "bouches-du-rhone": "13",
        "bas-rhin": "67", "haute-garonne": "31", "isere.gouv": "38",
        "loire-atlantique": "44", "haute-savoie": "74", "rhone.gouv": "69",
        "somme.gouv": "80", "alpes-de-haute-provence": "04",
        "hautes-alpes": "05", "ardeche.gouv": "07", "aveyron.gouv": "12",
        "doubs.gouv": "25", "finistere.gouv": "29", "indre.gouv": "36",
        "loiret.gouv": "45", "lot.gouv": "46", "cantal.gouv": "15",
        "charente.gouv": "16", "alpes-maritimes": "06", "ardennes.gouv": "08",
    }
    url_lower = url.lower()
    for key, code in _URL_DEPT_MAP.items():
        if key in url_lower:
            return code
    return None
    
def extract_numero_raa(text, source_url):
    if source_url:
        m = re.search(r'(\d{2}-\d{4}-\d{3})', source_url)
        if m:
            return m.group(1)
    m2 = re.search(r'\bN[°ºo]?\s*(\d{2}-\d{4}-\d{3})', text, flags=re.IGNORECASE)
    if m2:
        return m2.group(1)
    return None

def extract_metadata(text: str, attrap_metadata) -> Dict[str, Optional[str]]:
    metadata = {
        "source_pdf": attrap_metadata['url'],
        "numero_raa": None,
        "date_publication": None,
        "prefecture_id": None,
        "prefecture_name": None
    }

    # Numero RAA
    match = re.search(r"N°\s*(\S+)", text)
    if match:
        numero = match.group(1)
        metadata["numero_raa"] = numero
        dept_code = numero.split("-")[0]
        metadata["prefecture_id"] = dept_code
        metadata["prefecture_name"] = PREFECTURES.get(dept_code, "Unknown")

    # Date publication
    match = re.search(r"PUBLI[ÉE]\s+LE\s+(\d{1,2})\s+(\w+)\s+(\d{4})", text, re.IGNORECASE)
    if match:
        day, month_str, year = match.groups()
        month_num = MONTHS.get(month_str.upper())
        if month_num:
            metadata["date_publication"] = f"{year}-{month_num.zfill(2)}-{int(day):02d}"

    # Recherche dans le texte de tous les mots clés SERVICE, BUREAU, DIRECTION, SECRÉTARIAT
    # et tout ce qui suit jusqu'à un saut de ligne, un point, un tiret ou un point-virgule
    matches = re.findall(
        r"\b(SERVICE|BUREAU|DIRECTION|SECR[ÉE]TARIAT)\b\s*([^\n\.\-\;]*)",
        text,
        flags=re.IGNORECASE
    )

    # Pour éviter les doublons exacts
    seen = set()

    # Dictionnaire pour stocker les services regroupés par type
    services = {
        "direction": [],
        "bureau": [],
        "service": [],
        "secrétariat": []
    }

    # Fonction pour détecter le type d'un service à partir de son mot-clé
    def detect_type(word):
        word = word.lower()
        if "direction" in word:
            return "direction"
        elif "bureau" in word:
            return "bureau"
        elif "service" in word:
            return "service"
        elif "secrétariat" in word or "secretariat" in word:
            return "secrétariat"
        return None

    # Parcours de toutes les correspondances trouvées
    for m in matches:
        prefix = m[0]  # mot-clé : SERVICE, BUREAU, etc.
        suffix = m[1] if m[1] else ""  # reste de la ligne après le mot-clé

        # Concatène et nettoie les espaces inutiles
        value = (prefix + " " + suffix).strip()
        value = re.sub(r"\s+", " ", value)

        key = value.lower()

        # Ajoute uniquement si ce n'est pas déjà vu et que la chaîne est significative
        if key not in seen and len(value) > 5:
            seen.add(key)
            t = detect_type(prefix)
            # Ajoute le service dans la catégorie correspondante
            if t:
                services[t].append(value)

    # Supprime les doublons inclus dans d'autres chaînes plus longues
    for key in services:
        services[key] = [
            s for s in services[key]
            if not any(
                (s != other and s.lower() in other.lower())
                for other in services[key]
            )
        ]

    # Supprime les catégories vides pour ne garder que celles avec des valeurs
    services = {k: v for k, v in services.items() if v}

    # Stocke le résultat dans le dictionnaire final
    metadata["services"] = services

    # Retourne le dictionnaire mis à jour
    return metadata

def extract_metadata_v2(text: str, attrap_metadata: dict) -> Dict[str, Optional[str]]:
    # version améliorée d'extract_metadata qui exploite mieux les métadonnées Attrap
    # (champs 'date', 'name', 'url') en plus du texte OCR
    
    metadata = extract_metadata(text, attrap_metadata)

    # utilise la date Attrap si la date de publication n'a pas été trouvée dans le texte
    if metadata.get("date_publication") is None and attrap_metadata.get("date"):
        metadata["date_publication"] = attrap_metadata["date"]

    # extrait le département depuis l'URL si le numéro RAA est manquant ou non parsable
    if metadata.get("prefecture_name") in (None, "Unknown") or metadata.get("prefecture_id") in (None, "Unknown", "Spécial"):
        url = attrap_metadata.get("url", "")
        dept_from_url = _dept_code_from_url(url)
        if dept_from_url:
            metadata["prefecture_id"] = dept_from_url
            metadata["prefecture_name"] = PREFECTURES.get(dept_from_url, "Unknown")

    # numéro RAA depuis le nom du fichier Attrap si toujours absent
    if metadata.get("numero_raa") is None or metadata.get("numero_raa") == "Spécial":
        name = attrap_metadata.get("name", "")
        m = re.search(r"N°?\s*(\w+)", name)
        if m:
            metadata["numero_raa"] = m.group(1)

    return metadata