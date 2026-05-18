# Dataset football pour projet RAG

Ce dossier contient un petit corpus prêt à l'emploi pour un prototype RAG sur le football.

## Structure
- `data/raw/joueurs/` : fiches joueurs
- `data/raw/clubs/` : fiches clubs
- `data/raw/competitions/` : compétitions et grands résultats
- `data/raw/faq/` : exemples de questions-réponses

## Idées de questions de démo
- Qui a gagné la Coupe du Monde 2022 ?
- Qui a remporté la Ligue des champions 2020 ?
- Combien de Ballons d'Or a Messi ?
- Quel club a atteint la finale de Ligue des champions 2020 ?
- Qui a marqué un triplé en finale de la Coupe du Monde 2022 ?

## Conseils
- Tu peux garder ce dataset en `.txt` pour un MVP.
- Ensuite, tu peux ajouter un script de chunking pour découper les documents.
- Tu peux enrichir chaque chunk avec des métadonnées : source, type, année, catégorie.
