import re
from typing import List, Dict


def extract_annexes(text: str) -> List[Dict[str, str]]:
    # On coupe le texte en lignes pour pouvoir les analyser une par une
    lines = text.splitlines()

    # Liste qui va contenir toutes les annexes trouvées à la fin
    annexes = []

    # Variables pour stocker l’annexe en cours de lecture
    current_title = None        # le titre de l’annexe 
    current_content = []        # toutes les lignes de son contenu

    # on parcourt toutes les lignes du texte
    for line in lines:
        # on enlève les espaces inutiles au début et a la fin
        l = line.strip()

        # Si la ligne est vide, on passe à la suivante
        if not l:
            continue

        # Detection de l'annexe
        # On cherche une ligne qui commence par "ANNEXE"
        # + éventuellement un numéro (1, 2, I, II,...)
        # + éventuellement un séparateur comme "-" ou ":"
        if re.match(r'^ANNEXE\s*[\dIVXivx]*\s*[-:–—]?', l, re.IGNORECASE):

            # si on était déjà en train de lire une annexe,
            # ça veut dire qu’on vient d’en trouver une nouvelle donc on sauvegarde l’ancienne avant de passer à la suite
            if current_title is not None:
                annexes.append({
                    "titre": current_title,
                    "contenu": "\n".join(current_content).strip()
                })

            # On démarre une nouvelle annexe
            current_title = l

            # On vide le contenu
            current_content = []

        # Si on n’est pas sur un titre mais qu’on est déjà dans une annexe
        elif current_title is not None:
            # Alors cette ligne fait partie du contenu de l’annexe
            current_content.append(l)

    # une fois qu’on a fini de parcourir tout le texte,
    # on sauvegarde la dernière annexe 
    if current_title is not None:
        annexes.append({
            "titre": current_title,
            "contenu": "\n".join(current_content).strip()
        })

    # on retourne la liste des annexes trouvées
    return annexes