# pour chaque bloc d'arrêté, extraire les infos spécifiques à CET arrêté
from __future__ import annotations
import re
from typing import Dict, Optional

MONTHS = {
    "JANVIER": "01", "FÉVRIER": "02", "FEVRIER": "02", "MARS": "03",
    "AVRIL": "04", "MAI": "05", "JUIN": "06", "JUILLET": "07",
    "AOÛT": "08", "AOUT": "08", "SEPTEMBRE": "09", "OCTOBRE": "10",
    "NOVEMBRE": "11", "DÉCEMBRE": "12", "DECEMBRE": "12"
}

# Numéro d'arrêté (ex : n°2025-00444, n° 2026/00389)
_NUMERO_RE = re.compile(
    r"n[°ºo]\s*(\d[\d\-/]*)",
    re.IGNORECASE,
)

# Date de l'arrêté (ex : "du 11 avril 2025", "le 28 janvier 2026", "Fait à Paris, le 11 AVR. 2025")
_DATE_RE = re.compile(
    r"\b(?:du|le|,)\s+(\d{1,2})\s+([A-ZÉÈÊËÎÂÔÛÙÜÇa-zéèêëîâôûùüç\.]+)\s+(\d{4})",
    re.IGNORECASE,
)

# Fait à ... le ...
_FAIT_A_RE = re.compile(
    r"[Ff]ait\s+[àa]\s+([^,\n]+)[,\s]+le\s+(\d{1,2})\s+([A-ZÉÈÊËÎÂÔÛÙÜÇa-zéèêëîâôûùüç\.]+)\s+(\d{4})",
    re.IGNORECASE,
)

# Auteur (première ligne après le titre)
_AUTEUR_RE = re.compile(
    r"(le préfet|la préfète|le préfet de police|le maire|la directrice|le directeur|"
    r"le sous-préfet|la sous-préfète)",
    re.IGNORECASE,
)

# Verbe décisionnel
_VERBE_RE = re.compile(
    r"^\s*(arr[êe]te|d[ée]cide|d[ée]lib[eè]re|ordonne)\s*[:\s]*$",
    re.IGNORECASE | re.MULTILINE,
)

# Signataire (bloc après "Pour le préfet", "Signé", etc.)
_SIGNATURE_START_RE = re.compile(
    r"(fait\s+[àa]|sign[ée]e?|pour\s+le\s+pr[ée]fet\s+et\s+par)",
    re.IGNORECASE,
)

_TYPE_MAP = {
    "arrêté": "arrêté",
    "arrete": "arrêté",
    "arrête": "arrêté",
    "décision": "décision",
    "decision": "décision",
    "délibération": "délibération",
    "deliberation": "délibération",
    "ordonnance": "ordonnance",
}

_SERVICES_RE = re.compile(
    r"\b(SERVICE|BUREAU|DIRECTION|SECR[ÉE]TARIAT)\b\s*([^\n\.\-\;]*)",
    re.IGNORECASE
)


def _parse_date_iso(day: str, month_str: str, year: str) -> Optional[str]:
    # convertit jour/mois-texte/année en ISO 8601 (YYYY-MM-DD)
    month_clean = month_str.rstrip(".").upper()
    month_num = MONTHS.get(month_clean)
    if month_num:
        return f"{year}-{month_num}-{int(day):02d}"
    return None


def extract_arrete_info(block_text: str) -> Dict[str, Optional[str]]:
    
    # extrait les métadonnées propres à un seul arrêté depuis son bloc textuel
    # retourne un dict avec : numero, date_arrete, auteur, signataire, lieu, type, verbe
    
# Initialisation (on ajoute 'services' aux clés)
    info: Dict[str, any] = {
        "numero": None,
        "date_arrete": None,
        "auteur": None,
        "signataire": None,
        "lieu": None,
        "type": None,
        "verbe": None,
        "services": {} # Nouveau champ
    }

    lines = block_text.splitlines()

    # --- type & numéro (cherche dans les premières lignes) ---
    for line in lines[:10]:
        stripped = line.strip()
        low = stripped.lower()

        # type
        for key, val in _TYPE_MAP.items():
            if key in low:
                info["type"] = val
                break

        # numéro
        if info["numero"] is None:
            m = _NUMERO_RE.search(stripped)
            if m:
                info["numero"] = m.group(1).strip()

        if info["type"] and info["numero"]:
            break

    # --- auteur (cherche dans les premières lignes non vides après le titre) ---
    for line in lines[:15]:
        m = _AUTEUR_RE.search(line)
        if m:
            info["auteur"] = line.strip()
            break

    # --- verbe décisionnel ---
    m = _VERBE_RE.search(block_text)
    if m:
        info["verbe"] = m.group(1).lower()

    # --- Fait à / lieu / date arrêté ---
    m = _FAIT_A_RE.search(block_text)
    if m:
        info["lieu"] = m.group(1).strip().rstrip(",")
        info["date_arrete"] = _parse_date_iso(m.group(2), m.group(3), m.group(4))

    # Fallback : cherche la date dans le titre (ex "du 11 avril 2025")
    if info["date_arrete"] is None:
        for line in lines[:5]:
            m = _DATE_RE.search(line)
            if m:
                info["date_arrete"] = _parse_date_iso(m.group(1), m.group(2), m.group(3))
                if info["date_arrete"]:
                    break

    # --- signataire ---
    sig_lines: list[str] = []
    in_sig = False
    for line in lines:
        s = line.strip()
        if not s:
            if in_sig and sig_lines:
                # une ligne vide après la signature = on s'arrête
                break
            continue
        if _SIGNATURE_START_RE.search(s):
            in_sig = True
        if in_sig:
            sig_lines.append(s)
            # on limite à ~4 lignes pour le signataire
            if len(sig_lines) >= 5:
                break

    if sig_lines:
        info["signataire"] = " ".join(sig_lines)

    matches = _SERVICES_RE.findall(block_text)
    
    raw_services = {
        "direction": [], "bureau": [], "service": [], "secrétariat": []
    }
    seen = set()

    for m in matches:
        prefix = m[0].upper()
        suffix = m[1].strip()
        
        # Reconstruction et nettoyage
        full_name = re.sub(r"\s+", " ", f"{prefix} {suffix}").strip()
        key = full_name.lower()

        # Validation : pas de doublon et longueur minimale
        if key not in seen and len(full_name) > 5:
            seen.add(key)
            
            # Détermination de la catégorie
            category = None
            if "DIRECTION" in prefix: category = "direction"
            elif "BUREAU" in prefix: category = "bureau"
            elif "SERVICE" in prefix: category = "service"
            elif "SECR" in prefix: category = "secrétariat"
            
            if category:
                raw_services[category].append(full_name)

    # Nettoyage des inclusions (ex: "Service Com" vs "Service Communication")
    cleaned_services = {}
    for cat, names in raw_services.items():
        if not names:
            continue
            
        unique_names = [
            s for s in names 
            if not any((s != other and s.lower() in other.lower()) for other in names)
        ]
        if unique_names:
            cleaned_services[cat] = unique_names

    info["services"] = cleaned_services

    return info
