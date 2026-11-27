from pathlib import Path
import json
import argparse
import sys
import re

# Outil de Toimaya pour nettoyer les numéros (mis à jour por les nméros long)
def clean_num(num):
    if not num:
        return ""
    match = re.search(r'[\d]{2,4}(?:[-/][\d]+)+', num)
    return match.group() if match else num

from extractors.metadata import extract_metadata_v2  
from extractors.summary import extract_summary
from extractors.title_page import extract_title_pages
from extractors.segmentation import segment_arretes_blocks
from extractors.visas_articles import extract_visas_articles  
from extractors.autre import extract_autre
from extractors.hors_article import extract_hors_article
from extractors.voie_recours import extract_voie_recours
from extractors.annexe import extract_annexes

def diplomaatique(base_id: str, text: str, attrap_metadata: dict, out_dir_name: str) -> None:
    """
    Découpe le RAA en plusieurs fichiers JSON structurés.
    """
    # 1. On récupère les infos globales au début
    meta = extract_metadata_v2(text, attrap_metadata)
    summaries = {d.get("numero", ""): d for d in extract_summary(text)}
    
    # On prépare les dictionnaires de recherche (Sommaire & Titres)
    title_pages = {d.get("numero", ""): d for d in extract_title_pages(text)}

    # 2. DÉCOUPAGE PAR BLOCS 
    textes_arretes = segment_arretes_blocks(text)
    
    # On rassemble tous les numéros trouvés 
    ordered_nums = list(textes_arretes.keys())
    out_dir = Path(out_dir_name)
    out_dir.mkdir(parents=True, exist_ok=True) 

    print(f"Extraction de {len(ordered_nums)} arrêtés vers : {out_dir}")

    # Boucle sur chaque arrêté trouvé
    for idx, numero_acte in enumerate(ordered_nums):
        
        # On récupère le texte brut 
        block_text = textes_arretes.get(numero_acte, "")
        
        # 3. Extraction titres
        info_page = title_pages.get(numero_acte, {})
        if not info_page and block_text:
            current_titles = extract_title_pages(block_text) or []
            info_page = current_titles[0] if current_titles else {}
        
        # 4. Extraction Visas & Articles
        contenu_list = extract_visas_articles(block_text) or []
        # La fonction de Rayane renvoie une liste, on prend le premier élément
        contenu = contenu_list[0] if contenu_list else {"visas": [], "articles": [], "sur": "", "considerant": []}
        
        # Extraction des autres champs (hors article, annexes, voies de recours)
        autre_brut = extract_autre(block_text) or []
        hors_article_brut = extract_hors_article(block_text) or []
        annexes = extract_annexes(block_text) or []
        voies_recours = extract_voie_recours(block_text) or []

        # 5. Dictionnaire pour json final
        doc = {
            # --- en-tête 
            "id": f"{base_id}-{idx+1:02d}",
            "titre": info_page.get("titre", ""),
            "numero": info_page.get("numero") or clean_num(numero_acte), 
            "source": meta.get("source_pdf", ""),
            "numeroRAA": meta.get("numero_raa", ""),      
            "dateRAA": meta.get("date_publication", ""),  
            "origineRAA": f"recueil des actes administratifs de la préfecture de {meta.get('prefecture_name', 'la préfecture')}",
            "pagedébut": summaries.get(numero_acte, {}).get("page_debut", ""),
            "pagefin": summaries.get(numero_acte, {}).get("page_fin", ""),
            "nombrepages": summaries.get(numero_acte, {}).get("nb_pages", ""),
            "type": "arrêté",
            "dateArrete": info_page.get("date", ""),
            "auteur": info_page.get("auteur", ""),
            "service": [{"bureau": s} for s in (info_page.get("services", []) or [])],
            "signataire": info_page.get("signataire", ""),
            "lieu": info_page.get("lieu", ""),
            #données brutes
            "metadata_complet": meta,
            "summary": summaries.get(numero_acte, {}),
            "title_page": info_page,
            "texte_integral": block_text,
            #contenue juridique 
            "visas": [{"vu": v} for v in (contenu.get("visas") or [])],
            "sur": contenu.get("sur", ""),
            "verbe": "arrête",
            "considerant": contenu.get("considerant", []),
            "dispositif": { 
                "articles": [
                    {
                        "article": {
                            "titre": a.get("numero", ""),
                            "texte": a.get("texte", "")
                        }
                    } 
                    for a in (contenu.get("articles") or [])
                ] 
            },
            
            #  Pied de l'acte 
            "annexes": annexes,
            "autre": autre_brut,
            "horsArticle": hors_article_brut,
            "logos": "",
            "voiesRecours": voies_recours
        }
        # Enregistrement
        file_name = f"{base_id}-{idx+1:02d}.json"
        out_path = out_dir / file_name
        with out_path.open("w", encoding="utf-8") as fp:
            json.dump(doc, fp, ensure_ascii=False, indent=2)
            
        print(f" -> Créé : {file_name}")

def cli() -> None:
    p = argparse.ArgumentParser(description="Découpe un RAA en JSON structurés (Visas, Articles, Signataires...)")
    p.add_argument("raa_txt", help="Fichier texte OCR du RAA")
    p.add_argument("metadata", help="Fichier JSON des métadonnées Attrap")
    p.add_argument("--output", help="Dossier de sortie", default="output")
    args = p.parse_args()

    path_txt = Path(args.raa_txt)
    path_meta = Path(args.metadata)

    if not path_txt.exists() or not path_meta.exists():
        print("Erreur : Fichier(s) introuvable(s).")
        sys.exit(1)

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    
    base_id = path_txt.stem
    # On tente de lire en UTF-8, sinon on bascule sur l'encodage Windows pour garder les accents
    try:    
        text = path_txt.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = path_txt.read_text(encoding="latin-1")
    
    with open(path_meta, encoding="utf-8") as f:
        metadata = json.load(f)
        
    diplomaatique(base_id, text, metadata, args.output)
    print("\nOpération terminée avec succès.")

if __name__ == "__main__":
    cli()