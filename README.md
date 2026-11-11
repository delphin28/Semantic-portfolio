# Semantic Portfolio

Portfolio de connaissances : exploration des projets et compétences dans un graphe RDF, API FastAPI et validation SHACL avant publication.

**Livraison 0.1.0 — MVP local.** Les projets fournis sont fictifs. Le stockage est un fichier RDF persistant, interrogé avec RDFLib/SPARQL ; Fuseki, le GraphRAG et les modèles ML restent à intégrer.

## Démarrage avec Docker

Prérequis : Docker avec le plugin Compose.

```sh
cp .env.example .env
# Facultatif : renseigner INGEST_TOKEN dans .env pour autoriser les écritures.
docker compose up --build -d
```

Portfolio : http://localhost:8000 · Documentation API : http://localhost:8000/docs

Le volume `portfolio_data` conserve les données publiées. Sans `INGEST_TOKEN`, la consultation reste disponible et les écritures sont désactivées. Le port est lié à localhost ; le déploiement public avec HTTPS constitue une livraison distincte.

## Développement local

Prérequis : Python 3.11+ et Node.js 22.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.lock
pip install --no-deps -e .
npm ci --prefix frontend
npm run build --prefix frontend
uvicorn app.main:app --reload
```

Pour travailler sur l’interface avec rechargement automatique, lancer `npm run dev --prefix frontend` dans un second terminal, puis ouvrir http://localhost:5173. Vite transmet `/api` au backend sur le port 8000.

Pour activer les écritures, définir la variable d’environnement `INGEST_TOKEN` avant de démarrer Uvicorn. Le fichier `.env` est chargé par Compose, pas automatiquement par Uvicorn.

## API

| Méthode | Route | Fonction |
| --- | --- | --- |
| GET | `/api/health` | État du service et nombre de projets |
| GET | `/api/projects?skill=<URI>` | Projets, éventuellement filtrés |
| GET | `/api/skills` | Compétences et nombre de projets associés |
| GET | `/api/graph?skill=<URI>` | Nœuds et relations pour la visualisation |
| POST | `/api/validate` | Valider un document sans le publier, authentification requise |
| PUT | `/api/portfolio` | Remplacer tout le graphe publié, authentification requise |

Les écritures attendent `Authorization: Bearer <INGEST_TOKEN>` et un JSON `{"turtle": "..."}`. `PUT` remplace l’ensemble des données, sans fusion implicite. La publication suit : parsing Turtle → contrôle SHACL → écriture temporaire → remplacement atomique → mise à jour en mémoire. Une erreur de validation renvoie HTTP 422 avec la liste des violations. Les documents Turtle sont limités à 1 Mio, les requêtes JSON à 1 100 000 octets.

Exemple avec un client Python, après configuration du jeton dans l’environnement :

```python
import os
from pathlib import Path
import httpx

response = httpx.put(
    'http://localhost:8000/api/portfolio',
    headers={'Authorization': f"Bearer {os.environ['INGEST_TOKEN']}"},
    json={'turtle': Path('data/demo.ttl').read_text(encoding='utf-8')},
)
response.raise_for_status()
print(response.json())
```

## Validation et qualité

```sh
ruff check backend
ruff format --check backend
pytest -q
npm run build --prefix frontend
```

GitHub Actions exécute les tests backend, le contrôle de style, la compilation TypeScript et la construction Docker et le démarrage du conteneur. Le script `scripts/check_browser.py` vérifie aussi les parcours ordinateur/mobile avec Playwright et Chromium (serveur actif sur le port 8000 ; installer `playwright` séparément et disposer de `/usr/bin/chromium`). Les dépendances sont figées dans les fichiers `requirements*.lock` et `frontend/package-lock.json`.

Les contraintes couvrent les noms, descriptions, compétences référencées, dates et certaines relations orphelines. Elles ne constituent pas une garantie universelle de cohérence : les règles évolueront avec l’ontologie.

## Structure

```text
backend/app/       API, validation et stockage atomique
backend/tests/   Tests d’intégration et de persistance
data/              Ontologie, contraintes SHACL et exemples fictifs
frontend/          React, TypeScript, Vite et Cytoscape.js
queries/           Requêtes SPARQL de référence
docs/              Spécifications, architecture et feuille de route
```

## Limites du MVP

- Un seul processus Uvicorn et un seul écrivain : ne pas utiliser plusieurs workers ou réplicas avec le stockage fichier.
- Consultation limitée aux routes API prévues ; aucun endpoint SPARQL arbitraire n’est exposé.
- Pas d’extraction LLM, de résolution d’entités, de chatbot, de GNN ou de fine-tuning à ce stade.
- Pas de déploiement public automatique, d’administration graphique ou de gestion multi-utilisateur.
- Les libellés RDF utilisent `xsd:string` ; les libellés multilingues nécessiteront une évolution des shapes.

Voir [la feuille de route](docs/roadmap.md), [les décisions d’architecture](docs/architecture.md) et [les spécifications originales](docs/specifications.md).
