from __future__ import annotations
import re
from typing import Dict, Optional


# ISSN — identifiant unique du recueil (ex : "ISSN 0985-5955")
_ISSN_RE = re.compile(r"ISSN\s+([\d\-X]+)", re.IGNORECASE)

# Directeur de publication
_DIRECTEUR_RE = re.compile(
    r"Directeur\s+de\s+la\s+publication\s*[:\-]?\s*\n?\s*(.+)",
    re.IGNORECASE,
)

# Adresse internet de la préfecture
_URL_RE = re.compile(r"https?://[^\s]+", re.IGNORECASE)

# Adresse postale (ligne contenant "CEDEX")
_ADRESSE_RE = re.compile(r".+CEDEX.*", re.IGNORECASE)


def extract_main_page(text: str) -> Dict[str, Optional[str]]:
    """
    extrait les informations de la page de garde du RAA.
    on cherche uniquement dans les 80 premières lignes (page de garde).
    retourne un dict avec : issn, directeur, adresse, url_prefecture.
    """
    info: Dict[str, Optional[str]] = {
        "issn": None,
        "directeur": None,
        "adresse": None,
        "url_prefecture": None,
    }

    # On limite la recherche à la page de garde (début du document)
    lines = text.splitlines()[:80]
    header_text = "\n".join(lines)

    # ISSN
    m = _ISSN_RE.search(header_text)
    if m:
        info["issn"] = m.group(1).strip()

    # Directeur de publication
    m = _DIRECTEUR_RE.search(header_text)
    if m:
        info["directeur"] = m.group(1).strip()

    # Adresse postale (première ligne avec CEDEX)
    m = _ADRESSE_RE.search(header_text)
    if m:
        info["adresse"] = m.group(0).strip()

    # URL de la préfecture (première URL trouvée)
    m = _URL_RE.search(header_text)
    if m:
        info["url_prefecture"] = m.group(0).strip()

    return info