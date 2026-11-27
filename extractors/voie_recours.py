import re
from typing import List, Dict

_VDR_BLOCK_RE = re.compile(
    r'(VOIES?\s+ET\s+D[ÉE]LAIS?\s+DE\s+RECOURS|D[ÉE]LAIS?\s+ET\s+VOIES?\s+DE\s+RECOURS)'
    r'(.*?)'
    r'(?=\n\s*(?:ARTICLE\b|Fait\s+à|Vu\b|Considérant\b|$))',
    re.IGNORECASE | re.DOTALL
)



def _clean_bloc(bloc: str) -> str:
    bloc = re.sub(r'[ \t]+', ' ', bloc)
    bloc = re.sub(r'\n\s*\n+', '\n\n', bloc)
    bloc = re.sub(r'\n\s*-\s*', '\n- ', bloc)
    return bloc.strip()


def extract_voie_recours(texte: str) -> List[Dict[str, str]]:
    resultats = []

    for match in _VDR_BLOCK_RE.finditer(texte):
        bloc = match.group(0)

        resultats.append({
            
            "voieRecours": _clean_bloc(bloc)
        })

    return resultats