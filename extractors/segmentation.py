import re
from typing import Dict, List, Optional

#Capture les différents formats d'identifiants d'actes (ex: BSI, AP, NOR, N°)
_NUM_RE = re.compile(
    r'\b(?:'
    r'BSI-\d{4}-\d{3}-\d{2}|'                 # Format BSI
    r'D?(?:\d{1,3}[AB]?-)?\d{4}-\d{2}-\d{2}-\d{5}|' # Format standard avec/sans D, A, B
    r'AP\s*\d{4}\.\d+|'                    # Format AP avec espace optionnel
    r'\d{4}\.\d+|'                      # Format court
    r'[A-Z]{4}\d{7}[A-Z\d]|'             # Format alphanumérique long
    r'N°\s*[A-Z]{2,}/[A-Z0-9/\-\s]+'        # Format N° avec slash
    r')\b', 
    re.IGNORECASE
)

# identifie les lignes typiques d'un sommaire (points de suite, mots-clés)
_SUMMARY_RE = re.compile(
    r'\.{5,}\s*\d+|'                # Lignes de points menant à un numéro de page
    r'^\s*\d+\s*[-–]\s*|'           # Numéros de liste simples (1 - Titre)
    r'\bS\s*O\s*M\s*M\s*A\s*I\s*R\s*E\b|'
    r'\bT\s*A\s*B\s*L\s*E\b',
    re.IGNORECASE
)
#pour se limité aux résidus de pagination 
_FOOTER_NOISE_RE = re.compile(
    r'^\s*(?:Page\s*\d+|\d+\s*/\s*\d+|-\s*\d+\s*-|\d{1,3}\s*$|ISSN\s*[\d\-]+)\s*$',
    re.IGNORECASE
)

# Détecte le début d'une formulation juridique
# du genre"Vu", "Considérant", "Attendu", "Sur rapport", etc.
_CONTEXT_JURIDIQUE_RE = re.compile(
    r'^\s*(?:Vu|Considérant|Attendu|Sur\s+rapport|Vu\s+la\s+loi|Article\s+\d+)',
    re.IGNORECASE
)

def _est_une_reference_interne(ligne: str) -> bool:
    """
    Vérifie si un numéro d'acte trouvé est une simple citation juridique 
    (ex: "Vu l'arrêté n°...") plutôt que le titre d'un nouvel acte.
    """
    ligne_clean = ligne.strip()
    
    # 1. vérification: La ligne commence-t-elle par un terme juridique ?
    if _CONTEXT_JURIDIQUE_RE.match(ligne_clean):
        return True
    
    # 2. Vérification syntaxique : La ligne finit-elle par un séparateur de clause ?
    # car souvent, les citations se terminent par une virgule ou un point-virgule
    if ligne_clean.endswith(',') or ligne_clean.endswith(';'):
        return True
        
    # 3. Vérification de position : Le numéro est-il au milieu de la phrase ?
    # Si le numéro n'est pas au début (après nettoyage) et qu'il y a du texte avant lui,
    # c'est suspect pour un début d'acte.
    match = _NUM_RE.search(ligne_clean)
    if match:
        texte_avant = ligne_clean[:match.start()].strip()
        # S'il y a plus de 3 mots avant le numéro, c'est probablement une citation dans un paragraphe
        if len(texte_avant.split()) > 3:
            return True
            
    return False

def segment_arretes_blocks(text: str) -> Dict[str, str]:
    """
    Découpe le texte brut d'un RAA en blocs d'arrêtés individuels.
    Retourne un dictionnaire { "ID_ACTE": "TEXTE_INTEGRAL_BRUT" }.
    """
    lines = text.splitlines()
    blocks: Dict[str, str] = {}
    
    buffer_lignes: List[str] = []
    id_actuel: Optional[str] = None
    acte_demarre = False
    
    # Indicateur pour ignorer le début du fichier (sommaire, couverture) jusqu'au premier vrai acte
    premier_acte_valide_trouve = False

    for ligne in lines:
        # on ignore si c'est un résidu de pagination
        if id_actuel and _FOOTER_NOISE_RE.match(ligne):
            continue

        match_id = _NUM_RE.search(ligne)
        est_un_nouvel_acte = False
        id_courant = None

        if match_id:
            id_courant = match_id.group(0)
            
            if _est_une_reference_interne(ligne):
                #on ne coupe pas, on traite la ligne comme du texte normal
                est_un_nouvel_acte = False
            else:
                # c'est un vrai début d'acte potentiel
                # On vérifie aussi que ce n'est pas un doublon 
                if id_courant != id_actuel:
                    est_un_nouvel_acte = True

        if est_un_nouvel_acte:
            # 1. Sauvegarder le bloc précédent s'il est valide
            if id_actuel and buffer_lignes:
                texte_bloc = "\n".join(buffer_lignes)
                if _valider_bloc_actes(texte_bloc, buffer_lignes):
                    blocks[id_actuel] = texte_bloc
                    premier_acte_valide_trouve = True
            
            # 2. Initialiser de nouveau bloc
            id_actuel = id_courant
            buffer_lignes = [ligne] # On inclut la ligne du titre dans le nouvel acte
            
        else:
            # Pas de nouvel acte détecté 
            if premier_acte_valide_trouve or id_actuel:
                if id_actuel or acte_demarre:
                    buffer_lignes.append(ligne)

                elif not id_actuel and not acte_demarre:
                    # si on n'a pas encore d'ID mais qu'on voit du texte dense, 
                    # on peut commencer à stocker temporairement
                    # mais, on attend strictement le premier ID valide pour démarrer.
                    pass
            elif not premier_acte_valide_trouve and not id_actuel:
                # lorsque on est dans le sommaire ou la couverture, on ignore tout jusqu'au premier acte
                pass

    # sauvegarde du tout dernier bloc à la fin du document
    if id_actuel and buffer_lignes:
        texte_bloc = "\n".join(buffer_lignes)
        if _valider_bloc_actes(texte_bloc, buffer_lignes):
            blocks[id_actuel] = texte_bloc

    return blocks

def _valider_bloc_actes(texte: str, lignes: List[str]) -> bool:
    """
    Filtre de qualité pour s'assurer qu'on ne stocke pas des sommaires ou du bruit.
    """
    # 1. Rejet des blocs trop courts
    if len(lignes) < 5 or len(texte) < 200:
        return False
    
    # 2. rejet par densité s'il s'agit d'un sommaire
    if _SUMMARY_RE.search(texte):
        lignes_sommaire = [l for l in lignes if re.search(r'\.{5,}\s*\d+$', l)]
        if len(lignes_sommaire) > len(lignes) * 0.3: # Si >30% des lignes sont des lignes de sommaire
            return False
          
    return True