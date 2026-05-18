import re
import json
import unicodedata
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional
from config import load_config, RAGConfig

# --- Models ---

@dataclass
class DocumentMetadata:
    source: str
    domaine: str
    chemin_relatif: str
    catégorie: str
    compétition: str
    année: Optional[int]

@dataclass
class ProcessedDocument:
    text: str
    metadata: DocumentMetadata

@dataclass
class DocumentChunk:
    text: str
    chunk_id: int
    metadata: DocumentMetadata

# --- Pipeline Components ---

class TextCleaner:
    """Étape 1 : Nettoyage et uniformisation du texte."""
    
    def __init__(self, remove_html: bool = True):
        self.remove_html = remove_html
        
    def clean(self, text: str) -> str:
        # Suppression du formatage HTML en remplaçant par un espace pour éviter de coller les mots
        if self.remove_html:
            text = re.sub(r'<[^>]+>', ' ', text)
            
        # Uniformiser le texte : supprime les caractères de contrôle invisibles
        # (souvent source de bugs silencieux dans les embeddings NLP)
        text = "".join(ch for ch in text if unicodedata.category(ch)[0] != "C")
        
        # Remplacer les multi-espaces et sauts de ligne par un seul espace
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()

class MetadataStructurer:
    """Étape 2 : Structuration des données et ajout de métadonnées pour le filtrage et la traçabilité."""
    
    def __init__(self, metadata_mapping: Dict[str, Any] = None):
        self.metadata_mapping = metadata_mapping or {}

    def extract_year(self, text: str) -> Optional[int]:
        """Extrait une année vraisemblable (19xx ou 20xx) à l'aide d'une regex."""
        match = re.search(r'\b(19|20)\d{2}\b', text)
        return int(match.group(0)) if match else None

    def extract_metadata(self, filepath: Path, text: str) -> DocumentMetadata:
        filename = filepath.name
        text_lower = text.lower()
        
        # Utilisation du dossier parent brut pour la catégorie (Heuristique robuste)
        parent_dir_category = filepath.parent.name
        # On évite que la catégorie soit juste 'data_football' ou 'raw' si les dossiers sont mal imbriqués
        if parent_dir_category in ("data_football", "raw", "data", ""):
            parent_dir_category = "non classifié"
            
        metadata = DocumentMetadata(
            source=filename,
            domaine="football",
            chemin_relatif=str(filepath),
            catégorie=parent_dir_category,
            compétition="Coupe du Monde" if "coupe du monde" in text_lower else "Inconnue",
            année=self.extract_year(text)
        )
        
        # Enrichissement via le fichier metadata.json (ingestion structurée, écrase l'heuristique parent)
        if filename in self.metadata_mapping:
            record = self.metadata_mapping[filename]
            metadata.catégorie = record.get("category", metadata.catégorie)
            metadata.chemin_relatif = record.get("relative_path", metadata.chemin_relatif)
        elif metadata.catégorie == "non classifié":
            # Règle par défaut si l'heuristique du dossier échoue (Fallback classique)
            metadata.catégorie = "joueurs" if "messi" in filename.lower() or "mbappe" in filename.lower() else "article"
            
        return metadata
    
    def process(self, filepath: Path, cleaned_text: str) -> ProcessedDocument:
        meta = self.extract_metadata(filepath, cleaned_text)
        return ProcessedDocument(text=cleaned_text, metadata=meta)

class TextChunker:
    """Étape 3 : Découpage sémantique (Chunking).
    Garantit l'intégrité des mots et gère le chevauchement (overlap) entre les segments.
    """
    
    def __init__(self, chunk_size: int = 300, overlap: int = 50):
        # Assertions pour prévenir les dysfonctionnements logiques
        assert chunk_size > 0, "chunk_size doit être strictement positif"
        assert overlap >= 0, "overlap ne peut pas être négatif"
        assert overlap < chunk_size, "overlap doit être strictement inférieur à chunk_size"
        
        self.chunk_size = chunk_size
        self.overlap = overlap
        
    def chunk(self, structured_doc: ProcessedDocument) -> List[DocumentChunk]:
        text = structured_doc.text
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + self.chunk_size
            
            # Ne pas couper au milieu d'un mot : on recule jusqu'au dernier espace ou ponctuation
            if end < text_length:
                while end > start and text[end] not in (' ', '.', ',', '!', '?'):
                    end -= 1
                if end == start:  # Cas où un mot est plus long que le chunk_size (très rare)
                    end = start + self.chunk_size
                    
            chunk_text = text[start:end].strip()
            
            if chunk_text:
                # Création du chunk avec préservation des métadonnées paramétrées
                chunks.append(
                    DocumentChunk(
                        text=chunk_text,
                        chunk_id=len(chunks) + 1,
                        metadata=structured_doc.metadata
                    )
                )
                
            # Avancement mathématique garanti
            prev_start = start
            start = max(0, end - self.overlap)
            
            # Prévention absolue des boucles infinies
            if start <= prev_start:
                start = end  # Forcer l'avancement
                
        return chunks

# --- Orchestrateur ---

def build_rag_pipeline(config: RAGConfig):
    """Orchestrateur du pipeline métier."""
    print("Début de l'exécution du pipeline de preprocessing RAG.")
    
    folder_path = Path(config.input_folder)
    
    # ---------------------------------------------------------
    # Vérification de la présence des sources
    if not folder_path.exists():
        print(f"[ERREUR] Le répertoire source est introuvable : {config.input_folder}")
        return
    # ---------------------------------------------------------

    # Chargement dynamique des métadonnées (adaptation au dataset structuré)
    metadata_mapping = {}
    metadata_file = Path(config.metadata_file)
    if metadata_file.exists():
        print(f"[INFO] Chargement du fichier cible de métadonnées : {metadata_file.name}")
        try:
            with open(metadata_file, "r", encoding="utf-8") as f:
                metadata_list = json.load(f)
                metadata_mapping = {item["source"]: item for item in metadata_list}
        except json.JSONDecodeError as e:
            print(f"[ERREUR] Impossible de parser le fichier JSON de métadonnées : {e}")
            
    # Instanciation des briques de l'architecture logicielle
    cleaner = TextCleaner()
    structurer = MetadataStructurer(metadata_mapping=metadata_mapping)
    chunker = TextChunker(chunk_size=config.chunk_size, overlap=config.overlap) 
    
    final_chunks = []
    
    files = list(folder_path.rglob("*.txt"))
    for file in files:
        print(f"\n[INFO] Traitement du document : {file.name}")
        
        # Traitement des erreurs de lecture de fichiers
        try:
            raw_text = file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            print(f"[AVERTISSEMENT] Erreur d'encodage (UTF-8) sur le fichier {file.name}, on tente avec 'latin-1'.")
            try:
                raw_text = file.read_text(encoding="latin-1")
            except Exception as e:
                print(f"[ERREUR CRITIQUE] Impossible de lire {file.name}: {e}. Fichier ignoré.")
                continue
                
        # 1. Nettoyage
        cleaned_text = cleaner.clean(raw_text)
        print(f" - Nettoyage complété ({len(raw_text)} -> {len(cleaned_text)} caractères)")
        
        # 2. Structuration
        structured_doc = structurer.process(file, cleaned_text)
        print(f" - Métadonnées associées : catégorie='{structured_doc.metadata.catégorie}', année='{structured_doc.metadata.année}'")
        
        # 3. Chunking
        doc_chunks = chunker.chunk(structured_doc)
        print(f" - Découpage effectué : {len(doc_chunks)} segments (chunks) générés.")
        
        # On convertit les dataclasses en dict avant la sérialisation JSON
        final_chunks.extend([asdict(c) for c in doc_chunks])
        
    # 4. Sauvegarde (Export préparé pour l'ingestion en base vectorielle)
    with open(config.output_file, "w", encoding="utf-8") as f:
        json.dump(final_chunks, f, ensure_ascii=False, indent=2)
        
    print(f"\n[SUCCÈS] Pipeline terminé. {len(final_chunks)} segments ont été sauvegardés dans '{config.output_file}'.")

if __name__ == "__main__":
    # La configuration est injectée selon l'environnement (CLI ou valeurs par défaut)
    config = load_config()
    build_rag_pipeline(config)
