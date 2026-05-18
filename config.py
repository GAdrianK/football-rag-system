import argparse
import os
from dataclasses import dataclass
from typing import Optional

@dataclass
class RAGConfig:
    input_folder: str
    output_file: str
    chunk_size: int
    overlap: int
    metadata_file: Optional[str]

def load_config() -> RAGConfig:
    parser = argparse.ArgumentParser(description="Pipeline de preprocessing RAG (Football)")
    parser.add_argument("--input-folder", type=str, default="data_football", help="Dossier contenant les données brutes")
    parser.add_argument("--output-file", type=str, default="vectordb_ready_chunks.json", help="Fichier JSON de sortie")
    parser.add_argument("--chunk-size", type=int, default=150, help="Taille maximale des segments de texte")
    parser.add_argument("--overlap", type=int, default=30, help="Nombre de caractères de chevauchement entre les segments")
    parser.add_argument("--metadata-file", type=str, default="metadata.json", help="Nom du fichier de métadonnées (dans le dossier input)")
    
    args = parser.parse_args()
    
    return RAGConfig(
        input_folder=args.input_folder,
        output_file=args.output_file,
        chunk_size=args.chunk_size,
        overlap=args.overlap,
        metadata_file=os.path.join(args.input_folder, args.metadata_file)
    )
