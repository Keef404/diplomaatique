import re
from typing import List, Dict

def extract_autre(texte: str) -> List[Dict[str, str]]:
    """
    Extrait les coordonnées administratives présentes dans un bloc d'arrêté.
    Cible : adresses postales, numéros de téléphone, sites web, emails.
    Ces informations se trouvent généralement en bas de page ou en en-tête
    de l'administration émettrice.

    Args:
        texte: le texte brut du bloc arrêté

    Returns:
        Liste de dictionnaires {"type": ..., "valeur": ...}
        Dédoublonnée et ordonnée. Retourne [] si rien n'est trouvé.
    """
    resultats = []
    vus = set()

    # Détection des adresses postales
    # Ex: "5 rue Leblanc, 75911 PARIS CEDEX 15"
    # Ex: "45 avenue Alsace Lorraine - 01012 Bourg-en-Bresse Cedex"
    _ADRESSE_RE = re.compile(
        r'\d{1,4}\s+(?:rue|avenue|boulevard|allée|place|impasse|chemin|route)'
        r'[\w\s\-,]+\d{5}[\w\s\-]*',
        re.IGNORECASE
    )

    # Détection des numéros de téléphone français
    # Ex: "00 00 00 00 00" / "00 00 00 00 00"
    _TEL_RE = re.compile(
        r'(?:standard\s*:\s*|tél\.?\s*:?\s*|téléphone\s*:\s*)?'
        r'(?:0\d[\s\.\-]?\d{2}[\s\.\-]?\d{2}[\s\.\-]?\d{2}[\s\.\-]?\d{2})',
        re.IGNORECASE
    )

    # Détection des sites web
    # Ex: "www.drieat.ile-de-france.developpement-durable.gouv.fr"
    _WEB_RE = re.compile(
        r'(?:https?://)?(?:www\.)\S+\.(?:fr|com|org|gouv\.fr)',
        re.IGNORECASE
    )

    # Détection des emails
    # Ex: "service@exemple.invalid"
    _EMAIL_RE = re.compile(
        r'[a-zA-Z0-9.\-_+]+@[a-zA-Z0-9.\-_]+\.[a-zA-Z]{2,}',
        re.IGNORECASE
    )

    patterns = [
        (_ADRESSE_RE, "adresse"),
        (_TEL_RE,     "telephone"),
        (_WEB_RE,     "web"),
        (_EMAIL_RE,   "email"),
    ]

    for regex, type_coord in patterns:
        for match in regex.finditer(texte):
            valeur = match.group(0).strip()
            # Dédoublonnage : on ignore si déjà vu
            cle = (type_coord, valeur.lower())
            if valeur and cle not in vus:
                vus.add(cle)
                resultats.append({"type": type_coord, "valeur": valeur})

    return resultats