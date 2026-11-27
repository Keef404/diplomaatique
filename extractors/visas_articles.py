#découpe le texte en blocs d'arrêtés et extrait pour chacun les Vu…, Considérant…, et les Articles
from __future__ import annotations

import re
from typing import Dict, List, Tuple

# --- Nettoyage OCR ---

_NOISE_PATTERNS = [
    r"^\s*\d+\s*$",  # pages seules "1", "2", ...
    r"^\s*RECUEIL\s+DES\s+ACTES\s+ADMINISTRATIFS\b",
    r"^\s*PREFECTURE\s+DES\b",
    r"^\s*PREFET\s+DES\b",
    r"^\s*ISSN\b",
    r"^\s*Adresse\s+Internet\b",
    r"^\s*Directeur\s+de\s+la\s+publication\b",
    r"^\s*Pour\s+toute\s+correspondance\b",
    r"^\s*Standard\s*:\b",
    r"^\s*T[ée]l[ée]copie\b",
    r"^\s*Courriel\s*:\b",
    r"^\s*Adresse\s+Internet\s*:\b",
    r"^\s*Libert[ée]\s*Egalit[ée]\s*Fraternit[ée]\b",
    r"^\s*http[s]?://",  # lignes URL seules
]

_NOISE_RE = re.compile("|".join(f"(?:{p})" for p in _NOISE_PATTERNS), re.IGNORECASE)

def clean_ocr_text(text: str) -> str:
    #Supprime des lignes parasites qui sont fréquentes dans les OCR de RAA
    cleaned: List[str] = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            cleaned.append(line)
            continue
        if _NOISE_RE.search(s):
            continue
        cleaned.append(line)
    return "\n".join(cleaned)


# --- Regex de structure ---

_VU_RE = re.compile(r"^\s*VU\b", re.IGNORECASE)
_ARTICLE_RE = re.compile(r"^\s*ARTICLE\b", re.IGNORECASE)

# capte le numéro même si collé au texte (ex "ARTICLE 4La")
_ARTICLE_NUM_RE = re.compile(
    r"^\s*ARTICLE\s+([0-9]+(?:er)?|PREMIER|[IVXLC]+|[A-Z]+)",
    re.IGNORECASE,
)

# détecte le début d’un arrêté (ligne de titre avec numéro ou "préfectoral")
_ARRETE_START_RE = re.compile(
    r"^\s*arr[êe]t[ée].{0,120}(pr[ée]f|pr[ée]fect|pr[ée]fectoral|n[°ºo]|\bdu\b)",
    re.IGNORECASE,
)

_ARRETE_LINE_RE = re.compile(r"^\s*(l\s*[’']?\s*)?arr[êe]te\s*$", re.IGNORECASE)

# détecte la fin d’un arrêté (signature)
_SIGNATURE_RE = re.compile(
    r"^\s*(FAIT\s+A|FAIT\s+À|SIGNE|SIGN[ÉE]E?|POUR\s+LE\s+PREF|POUR\s+LE\s+PR[ÉE]F|LA\s+PREF)\b",
    re.IGNORECASE,
)

_SUR_RE = re.compile(r"^\s*SUR\b", re.IGNORECASE)
_CONSID_RE = re.compile(r"^\s*CONSID[ÉE]RANT\b", re.IGNORECASE)


# --- API principale ---

def extract_visas_articles(text: str) -> List[Dict[str, object]]:
    """
    Découpe un texte (OCR) en blocs d'arrêtés puis extrait:
    - visas ("Vu ...")
    - sur ("Sur ...")
    - considérants ("Considérant ...")
    - articles (numéro + texte)
    """

    lines = text.splitlines()
    blocks: List[List[str]] = []
    current_block: List[str] = []

    # Découpage en arrêtés
    for i in range(len(lines)):
        line = lines[i].strip()
        if _ARRETE_START_RE.search(line):
            if current_block:
                blocks.append(current_block)
            current_block = [lines[i]]
        else:
            if current_block:
                current_block.append(lines[i])

    if current_block:
        blocks.append(current_block)

    # Si ya aucun début d'arrêté détecté on traite tout le texte comme un bloc unique
    if not blocks and lines:
        blocks = [lines]

    results: List[Dict[str, object]] = []
    for block in blocks:
        visas, sur, considerant = _extract_visas_sur_considerant(block)
        articles = _extract_articles(block)
        results.append(
            {
                "visas": visas,
                "sur": sur,
                "considerant": considerant,
                "articles": articles,
            }
        )

    return results

def _split_text_into_blocks(text: str) -> List[str]:
    """Helper pour récupérer le texte brut des blocs pour les autres extracteurs."""
    lines = text.splitlines()
    blocks = []
    current_block = []
    
    for i in range(len(lines)):
        line = lines[i].strip()
        if _ARRETE_START_RE.search(line):
            if current_block:
                blocks.append("\n".join(current_block))
            current_block = [lines[i]]
        else:
            if current_block:
                current_block.append(lines[i])
    
    if current_block:
        blocks.append("\n".join(current_block))
        
    return blocks if blocks else [text]

def extract_arrete_info(block_text: str) -> dict:
    """Helper vide pour compatibilité avec diplomaatique.py si besoin"""
    return {}

# --- Fonctions d'extraction internes ---

def _split_vu_line(line: str) -> List[str]:
    """Découpe une ligne qui contient plusieurs 'Vu ...' successifs."""
    indices = [m.start() for m in re.finditer(r"\bVU\b", line, flags=re.IGNORECASE)]
    if not indices:
        return [line.strip()]

    parts: List[str] = []
    for idx, start in enumerate(indices):
        end = indices[idx + 1] if idx + 1 < len(indices) else len(line)
        chunk = line[start:end].strip()
        if chunk:
            parts.append(chunk)
    return parts


def _extract_visas_sur_considerant(lines: List[str]) -> Tuple[List[str], str, List[str]]:
    visas: List[str] = []
    sur = ""
    considerant: List[str] = []

    current_vu = ""
    current_cons = ""
    in_visas = False
    in_sur = False
    in_cons = False

    for line in lines:
        s = line.strip()
        if not s:
            continue

        if _ARTICLE_RE.match(s) or _SIGNATURE_RE.match(s) or _ARRETE_LINE_RE.match(s):
            if current_vu:
                visas.append(current_vu.strip())
                current_vu = ""
            if current_cons:
                considerant.append(current_cons.strip())
                current_cons = ""

            if in_visas or in_sur or in_cons:
                break
            continue

        if _VU_RE.match(s):
            if current_vu:
                visas.append(current_vu.strip())
                current_vu = ""
            if current_cons:
                considerant.append(current_cons.strip())
                current_cons = ""

            in_visas = True
            in_sur = False
            in_cons = False

            parts = _split_vu_line(s)
            for part in parts[:-1]:
                visas.append(part.strip())
            current_vu = parts[-1].strip() if parts else ""
            continue

        if _SUR_RE.match(s):
            if current_vu:
                visas.append(current_vu.strip())
                current_vu = ""
            if current_cons:
                considerant.append(current_cons.strip())
                current_cons = ""

            in_visas = False
            in_sur = True
            in_cons = False
            sur = f"{sur} {s}".strip() if sur else s
            continue

        if _CONSID_RE.match(s):
            if current_vu:
                visas.append(current_vu.strip())
                current_vu = ""
            if current_cons:
                considerant.append(current_cons.strip())

            current_cons = s
            in_visas = False
            in_sur = False
            in_cons = True
            continue

        if in_visas and current_vu:
            current_vu = f"{current_vu} {s}".strip()
        elif in_sur:
            sur = f"{sur} {s}".strip() if sur else s
        elif in_cons:
            current_cons = f"{current_cons} {s}".strip()

    if current_vu:
        visas.append(current_vu.strip())
    if current_cons:
        considerant.append(current_cons.strip())

    return visas, sur, considerant


def _extract_articles(lines: List[str]) -> List[Dict[str, str]]:
    articles: List[Dict[str, str]] = []
    current_num = ""
    current_lines: List[str] = []
    in_articles = False

    for line in lines:
        s = line.strip()
        if not s:
            continue

        if _SIGNATURE_RE.match(s):
            break

        if _ARTICLE_RE.match(s):
            in_articles = True
            if current_lines:
                articles.append(
                    {
                        "numero": current_num,
                        "texte": " ".join(current_lines).strip(),
                    }
                )

            m = _ARTICLE_NUM_RE.match(s)
            current_num = m.group(1) if m else ""
            rest = s[m.end():].strip(" -:\t") if m else s
            current_lines = [rest] if rest else []

        elif in_articles:
            current_lines.append(s)

    if current_lines:
        articles.append(
            {
                "numero": current_num,
                "texte": " ".join(current_lines).strip(),
            }
        )

    return articles