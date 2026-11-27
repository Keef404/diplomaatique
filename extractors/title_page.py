from __future__ import annotations
import re
from typing import List, Dict, Optional

# Nadhifat : Amélioration pour capter plus de formats de numéros (ex: N°DL/2026)
_NUM_RE = re.compile(r"(?:\b\d{2}-\d{4}-\d{2}-\d{2}-\d{5}\b|N°[A-Z]{2,}/[A-Z0-9/ ]+)")

# HEAD : Tes extractions de métadonnées
_LIEU_RE = re.compile(r"Fait\s+à\s+([\w\s-]+)(?:,|\s+le)", re.IGNORECASE)
_AUTEUR_RE = re.compile(r"(Le\s+Préfet|Le\s+Directeur|Le\s+Sous-Préfet|La\s+Directrice)[\s\w-]+", re.IGNORECASE)
_SERVICE_RE = re.compile(r"^(Direction|Préfecture|Service|Secrétariat|Bureau|Unité)\s+.*$", re.MULTILINE | re.IGNORECASE)

# Fusion : Combine tes dates détaillées avec la détection "SIGNÉ" de Nadhifat
_DATE_RE = re.compile(r"(?:le|du)\s+(\d{1,2}\s+(?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre|\w+)\s+\d{4})", re.IGNORECASE)
_SIGNATAIRE_RE = re.compile(r"(?:Le\s+Préfet|Le\s+Directeur|La\s+Directrice|Le\s+Sous-Préfet|SIGNÉ).*?,\s*\n+([A-ZÉÈÀÂÎÔÛ\s\-]{3,})", re.DOTALL | re.IGNORECASE)


# --- FONCTIONS UTILITAIRES ---

def _clean_title(raw: str) -> str:
    """
    Cette fonction nettoie et normalise la chaîne de caractères d'un titre.
    Supprime les résidus de pagination par ex: "(3 pages) Page 3" et 
    les espaces pour obtenir une ligne propre. 
    """
    cleaned = re.sub(r"\(\d+\s*pages?\)\s*Page\s*\d+", "", raw, flags=re.I)
    return re.sub(r"\s+", " ", cleaned).strip(" -—–\t\r\n")

def extract_dossier(text_bloc: str) -> Optional[str]:
    # Cherche un numéro de dossier dans le texte. Renvoie le numéro ou None.
    pattern = re.compile(r'(?i)(?:dossier|n[°ºo]\s*dossier|dossier\s*n[°ºo]?)\s*[:\-]?\s*([A-Z0-9\-\_]+)')
    match = pattern.search(text_bloc)
    if match:
        return match.group(1).strip()
    return None

def extract_title_with_keyword(text: str) -> Optional[str]:
    """ 
    Recherche un mot-clé (ARRÊTÉ, DÉCISION...) et capture le titre
    qui suit, en s'arrêtant à des marqueurs de fin (Fonction de Nadhifat).
    """
    pattern = re.compile(r"""
        (
            (?:ARR[EÊ]T[EÉ]|D[EÉ]CISION|AVIS|ORDONNANCE)
            .*?
        )
        (?=
            \s*(?:\bVU\b|\bCONSIDÉRANT\b|\bLE PR[EÉ]FET\b)
          | \n\s*\n
        )
    """, re.DOTALL | re.IGNORECASE | re.VERBOSE)

    match = pattern.search(text)
    if match:
        raw_title = match.group(1)
        return _clean_title(raw_title)
    return None


# --- FONCTION PRINCIPALE ---

def extract_title_pages(text: str) -> List[Dict[str, str]]:
    """ Extrait les titres et les métadonnées globales du texte. """
    
    # 1. Extraction des informations de contexte globales (Ton code HEAD)
    services_trouves = []
    for match in _SERVICE_RE.finditer(text):
        service_nom = match.group(0).strip(" -—–\t\r\n/")
        if service_nom and service_nom not in services_trouves:
            services_trouves.append(service_nom)

    lieu_match = _LIEU_RE.search(text)
    lieu_trouve = lieu_match.group(1).strip() if lieu_match else ""

    date_match = _DATE_RE.search(text)
    date_trouvee = date_match.group(1).strip() if date_match else ""

    auteur_match = _AUTEUR_RE.search(text)
    auteur_trouve = auteur_match.group(0).strip() if auteur_match else "le préfet"

    sign_match = _SIGNATAIRE_RE.search(text)
    sign_trouve = sign_match.group(1).strip() if sign_match else ""

    lines = text.splitlines()
    results: List[Dict[str, str]] = []
    seen: set[str] = set()
    i, n = 0, len(lines)

    while i < n:
        line = lines[i]
        match = _NUM_RE.search(line)
        
        if not match:
            i += 1
            continue

        numero = match.group()
        if numero in seen:
            i += 1
            continue
        seen.add(numero)
        
        # Reconstruction du titre (Logique robuste de Nadhifat)
        title_parts: list[str] = [line.strip()]
        
        j = i + 1
        while j < n :
            nxt = lines[j].strip()
            
            # On ne s'arrête plus aux lignes vides, on stoppe au prochain numéro
            if _NUM_RE.search(nxt) or re.fullmatch(r"\d+", nxt):
                break
            
            if re.match(r"^(?:VU|CONSID[EÉ]RANT|LE PR[EÉ]FET)", nxt, re.IGNORECASE):
                title_parts.append(nxt)
                break

            title_parts.append(nxt)
            
            if re.search(r"\(\d+\s*pages?\)\s*Page\s*\d+", nxt, re.I):
                break
            j += 1

        bloc_texte = "\n".join(title_parts)
        titre_robuste = extract_title_with_keyword(bloc_texte)
        titre_final = titre_robuste if titre_robuste else _clean_title(bloc_texte)
        
        # Le dictionnaire final ultra-complet (Ton code + le sien)
        results.append({
            "numero": numero, 
            "titre": titre_final,
            "lieu": lieu_trouve,
            "auteur": auteur_trouve,
            "date": date_trouvee,
            "signataire": sign_trouve,
            "services": services_trouves, 
            "dossier": extract_dossier(titre_final)
        })
        i = max(j, i + 1)

    return results