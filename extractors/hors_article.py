import re
from typing import List, Dict

def extract_hors_article(texte: str) -> List[Dict[str, str]]:
    """
    Extrait les blocs structurés présents dans un arrêté mais en dehors
    du dispositif légal (VU / CONSIDÉRANT / ARTICLE).
    Cible : ordres du jour de réunion, créneaux horaires, listes de dossiers.

    Args:
        texte: le texte brut du bloc arrêté

    Returns:
        Liste de dictionnaires {"type": ..., "contenu": ...}
        Dédoublonnée et ordonnée. Retourne [] si rien n'est trouvé.
    """
    resultats = []
    vus = set()

    # Détection des en-têtes de réunion
    # Ex: "Réunion du vendredi 23 janvier 2026"
    # Ex: "Séance du 15 mars 2026 - Salle Paul DELOUVRIER"
    _REUNION_RE = re.compile(
        r'(?:réunion|séance)\s+du\s+\w+\s+\d{1,2}\s+\w+\s+\d{4}.*',
        re.IGNORECASE
    )

    # Détection des créneaux horaires
    # Ex: "9h00  Extension de 515m²..."
    # Ex: "10h45 Création d'un ensemble commercial..."
    _HORAIRE_RE = re.compile(
        r'^\s*\d{1,2}h\d{2}\s+.+',
        re.IGNORECASE | re.MULTILINE
    )

    # Détection des références de dossiers
    # Ex: "Dossier n° D75-2025-259"
    # Ex: "Dossier nº A75-2025-258A"
    _DOSSIER_RE = re.compile(
        r'dossier\s+n[°º]\s*[A-Z]?\d{2}-\d{4}-\d{3}[A-Z]?',
        re.IGNORECASE
    )

    patterns = [
        (_REUNION_RE, "reunion"),
        (_HORAIRE_RE, "horaire"),
        (_DOSSIER_RE, "dossier"),
    ]

    for regex, type_bloc in patterns:
        for match in regex.finditer(texte):
            contenu = match.group(0).strip()
            # Dédoublonnage : on ignore si déjà vu
            cle = (type_bloc, contenu.lower())
            if contenu and cle not in vus:
                vus.add(cle)
                resultats.append({"type": type_bloc, "contenu": contenu})

    return resultats