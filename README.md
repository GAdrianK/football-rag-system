# Football RAG System 

Ce projet implémente un pipeline complet de prétraitement et d'ingestion de données pour un système **RAG (Retrieval-Augmented Generation)** centré sur le domaine du football.

## Objectif

L'objectif de ce projet est de transformer des données textuelles brutes non structurées (biographies de joueurs, historiques de clubs, résultats de compétitions, FAQ) en morceaux de textes (chunks) enrichis de métadonnées, prêts à être injectés dans une base de données vectorielle (Vector DB) pour alimenter un modèle de langage (LLM).

## Architecture du projet

```
football-rag-system/
├── data_football/           # Données brutes organisées par catégories
│   ├── data/raw/
│   │   ├── clubs/           # Textes sur les clubs (PSG, Real Madrid...)
│   │   ├── joueurs/         # Textes sur les joueurs (Messi, Zidane...)
│   │   ├── competitions/    # Textes sur les tournois (Coupe du Monde...)
│   │   └── faq/             # Questions/Réponses
│   └── metadata.json        # Dictionnaire des métadonnées associées
├── rag_preprocessing.py     # Script principal du pipeline RAG
├── config.py                # Configuration (taille des chunks, overlap...)
├── vectordb_ready_chunks.json # Résultat final généré par le pipeline
└── tests/                   # Tests unitaires du pipeline
```

## Fonctionnalités du Pipeline

1. **Extraction de texte structurée** : Lecture récursive des fichiers textes organisés en sous-dossiers thématiques.
2. **Nettoyage et Normalisation** : Suppression des espaces superflus, caractères invisibles, et normalisation Unicode (idéal pour les articles web ou Wikipédia).
3. **Chunking intelligent (LangChain)** : Découpage sémantique du texte en morceaux de taille définie (chunks) via `RecursiveCharacterTextSplitter`, avec un système d'*overlap* pour ne pas perdre le contexte entre deux morceaux.
4. **Enrichissement par Métadonnées** : Injection automatique de métadonnées (catégorie, entité, source, date d'ingestion) à chaque chunk pour permettre un filtrage fin lors de la recherche vectorielle.
5. **Génération du format cible** : Export au format JSON standardisé, prêt à être ingéré par des solutions comme Pinecone, Weaviate, ChromaDB ou Qdrant.

## Utilisation

Assurez-vous d'avoir **Python 3.9+** installé.

Installez les dépendances nécessaires (si un fichier `requirements.txt` est présent) :

```bash
pip install -r requirements.txt
```

*(Ou installez manuellement `langchain` et les autres librairies requises).*

Pour lancer le pipeline de génération des chunks :

```bash
python rag_preprocessing.py
```

Le script lira les données depuis `data_football/data/raw/` et génèrera le fichier `vectordb_ready_chunks.json` contenant tous les fragments de texte prêts pour l'embedding.

### Exemple de rendu (`vectordb_ready_chunks.json`)

```json
[
  {
    "id": "abc123def456...",
    "text": "Le Paris Saint-Germain (PSG) est un club de football professionnel basé à Paris...",
    "metadata": {
      "source": "psg_histoire.txt",
      "category": "clubs",
      "entity": "PSG",
      "date_ingested": "2023-10-25T14:30:00Z"
    }
  }
]
```

## Tests

Pour vérifier le bon fonctionnement du découpage et de la structuration, lancez les tests unitaires :

```bash
pytest tests/
```
