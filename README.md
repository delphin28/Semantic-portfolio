# Semantic Portfolio

Portfolio de connaissances : exploration des projets et compétences dans un graphe RDF, API FastAPI et validation SHACL avant publication.

**Livraison 0.2.1.** Fuseki/TDB2 assure le stockage dans Docker Compose. Le mode fichier de la v0.1 reste disponible. Le portfolio fourni présente quatre projets issus des dépôts publics de `delphin28`, avec sources et limites documentées. GraphRAG et les modèles ML restent à intégrer.

## Démarrage avec Fuseki

Prérequis : Docker avec le plugin Compose. Le premier build télécharge la distribution officielle Apache Fuseki 5.3.0, vérifiée par SHA-512, et une image Java 21.

```sh
cp .env.example .env
# Générer un secret : python -c "import secrets; print(secrets.token_urlsafe(32))"
# Renseigner INGEST_TOKEN dans .env pour autoriser les écritures et exports.
docker compose up --build -d
```

Portfolio : http://localhost:8000 · Documentation API : http://localhost:8000/docs

Fuseki démarre **vide** : aucune donnée distante n’est créée ou écrasée au démarrage de l’API. Pour publier les projets GitHub vérifiés, installer les dépendances Python ci-dessous, définir `INGEST_TOKEN` dans le terminal avec la même valeur que dans `.env`, puis lancer :

```sh
python scripts/portfolio.py publish --file data/portfolio.ttl
```

Sans jeton, la consultation reste disponible et les écritures/exports sont désactivés. Le volume `fuseki_data` conserve le dataset. Fuseki n’expose aucun port sur l’hôte ; son réseau Docker est interne. L’API est liée à localhost. HTTPS et hébergement public seront traités séparément.

## Développement local et mode fichier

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

Par défaut, Uvicorn utilise le stockage fichier et `data/portfolio.ttl` si le fichier persistant n’existe pas. `npm run dev --prefix frontend` démarre Vite sur http://localhost:5173, avec `/api` transmis au backend sur le port 8000.

Pour connecter Uvicorn à un Fuseki existant, définir `STORAGE_BACKEND=fuseki` et `FUSEKI_DATASET_URL=https://votre-serveur/portfolio`. Le dataset doit déjà exister et autoriser les requêtes et les écritures Graph Store. `FUSEKI_USER` et `FUSEKI_PASSWORD` permettent l’authentification Basic si le serveur la demande ; utiliser HTTPS hors réseau local privé. Les URL ne doivent contenir ni identifiants ni paramètres. Cet adaptateur accède directement au service privé et ignore les variables de proxy sortant.

Pour conserver Docker avec le stockage fichier :

```sh
docker compose -f compose.file.yaml up --build -d
```

Le volume `portfolio_data` de la v0.1 reste utilisé dans ce mode. Un seul worker/processus est autorisé pour le fichier ; plusieurs clients/processus peuvent partager Fuseki. Une seule instance Fuseki doit ouvrir son volume TDB2.

Le fichier `.env` est chargé par Compose, pas par Uvicorn ou les scripts Python. Exporter `INGEST_TOKEN` dans l’environnement du terminal avant d’utiliser les scripts.

## API et rapports de validation

| Méthode | Route | Fonction |
| --- | --- | --- |
| GET | `/api/health` | État, version, mode de stockage et nombre de projets |
| GET | `/api/projects?skill=<URI>` | Projets, éventuellement filtrés |
| GET | `/api/skills` | Compétences et nombre de projets associés |
| GET | `/api/graph?skill=<URI>` | Nœuds et relations pour la visualisation |
| POST | `/api/validate` | Validation et rapport Turtle dans la réponse JSON, sans publication |
| POST | `/api/validate/report` | Télécharger un rapport SHACL RDF/Turtle |
| GET | `/api/portfolio` | Exporter le graphe publié au format Turtle |
| PUT | `/api/portfolio` | Remplacer entièrement le graphe publié |

Les quatre dernières opérations exigent `Authorization: Bearer <INGEST_TOKEN>`. Les POST/PUT attendent un JSON `{"turtle": "..."}`. `PUT` remplace le graphe publié sans fusion et conserve les autres graphes du dataset.

La validation suit : taille → parsing Turtle → présence d’un projet → SHACL. Les échecs renvoient HTTP 422 et indiquent `stage` (`input`, `syntax`, `shacl`). Un véritable `sh:ValidationReport` est fourni uniquement lorsque SHACL a pu s’exécuter : `reportTurtle` vaut `null` avant cette étape. Les documents Turtle sont limités à 1 Mio, les requêtes JSON à 1 100 000 octets.

`POST /api/validate/report` retourne `text/turtle` en pièce jointe, avec HTTP 200 si conforme ou HTTP 422 si SHACL trouve des violations. Les erreurs de syntaxe/d’entrée restent des réponses JSON HTTP 422. Le rapport n’est pas conservé sur le serveur.

```sh
# Export ; refuse d’écraser un fichier existant.
python scripts/portfolio.py export --output portfolio-backup.ttl
# Rapport conforme ou non conforme, sans publication.
python scripts/portfolio.py report --file data/demo.ttl --output validation-report.ttl
# Publication d’un graphe complet, après validation.
python scripts/portfolio.py publish --file portfolio-backup.ttl
```

Le script retourne le code 2 lorsqu’un rapport SHACL non conforme a été enregistré. Une erreur réseau ou de stockage renvoie une erreur sans relance automatique. Après une publication dont la réponse est perdue, vérifier l’état du graphe : la transaction peut avoir été validée par Fuseki.

## Migrer depuis la v0.1

Aucune migration automatique n’écrase les données existantes.

1. Depuis ce même répertoire et avec le même nom de projet Compose, démarrer la v0.2 en mode fichier : `docker compose -f compose.file.yaml up --build -d`. Elle retrouve le volume `portfolio_data` de la v0.1.
2. Avec le jeton configuré, exporter : `python scripts/portfolio.py export --output migration-v01.ttl`.
3. Arrêter le service fichier : `docker compose -f compose.file.yaml down`. Ne pas utiliser `-v`.
4. Démarrer Fuseki : `docker compose up --build -d`.
5. Publier la sauvegarde : `python scripts/portfolio.py publish --file migration-v01.ttl`.
6. Vérifier les projets affichés et conserver la sauvegarde. L’ancien volume fichier reste intact.

## Validation et qualité

```sh
ruff check backend scripts
ruff format --check backend scripts
pytest -q
npm run build --prefix frontend
```

Les tests nécessitant Fuseki sont ignorés sans configuration. Sur un dataset **jetable uniquement**, ils vérifient publication, rejet, lectures concurrentes et indépendance des graphes :

```sh
FUSEKI_TEST_URL=http://localhost:3030/portfolio pytest -q backend/tests/integration
```

Ces tests remplacent le graphe publié. Ne jamais pointer vers un dataset de production. Pour tester aussi un vrai redémarrage Docker, ajouter `FUSEKI_RESTART_CONTAINER=<nom-du-conteneur-jetable>`.

GitHub Actions exécute les tests backend, le style, la compilation frontend, le démarrage du conteneur applicatif et les tests sur un vrai Fuseki avec redémarrage et volume persistant. `scripts/check_browser.py` couvre les parcours ordinateur/mobile avec Playwright et Chromium (serveur sur le port 8000, projets réels ou exemples publiés, package `playwright` et `/usr/bin/chromium` requis séparément).

Les dépendances sont figées dans `requirements*.lock` et `frontend/package-lock.json`.

## Projets GitHub et provenance

`data/portfolio.ttl` présente Delph Vault, le modèle Java de bibliotheque-app, AWS IP Lookup (TP DevOps) et Django Polls (tutoriel). Chaque fiche expose son dépôt, les sources liées à une révision précise et les limites du périmètre observé. Aucun dépôt privé n’est inclus.

`data/github-sources.json` conserve les extraits justificatifs, leurs lignes, les SHA de fichiers et les révisions consultées. Le graphe est construit hors ligne à partir de cette revue manuelle :

```sh
python scripts/build_github_portfolio.py
```

La création du dépôt GitHub est enregistrée séparément de la date de début du projet. En l’absence d’information explicite, les dates et le statut restent inconnus. Les projets d’apprentissage sont identifiés. Les compétences représentent les technologies attestées par les sources, sans attribuer un niveau d’expertise.

Le mode fichier utilise ces données uniquement au premier démarrage ; les données persistantes existantes sont préservées. Fuseki reste vide au premier démarrage jusqu’à une publication explicite. `data/demo.ttl` demeure un jeu fictif pour les tests et démonstrations, identifié par `ex:isDemo true`.

Cette revue constitue une base de préparation du corpus v0.3, sans extraction LLM ni métrique F1 à ce stade. Voir [les choix éditoriaux et les sources](docs/github-projects.md).

## Structure

```text
backend/app/                 API, validation, adaptateurs fichier et Fuseki
backend/tests/               Tests backend et intégration Fuseki
infra/fuseki/                Image Apache Fuseki/TDB2 et contrôle de santé
data/                        Ontologie, contraintes SHACL, projets sourcés et fixtures
frontend/                    React, TypeScript, Vite et Cytoscape.js
scripts/                     Publication, export, rapports et contrôle navigateur
queries/                     Requêtes SPARQL de référence
docs/                        Spécifications, architecture et feuille de route
```

## Limites

- Les écritures concurrentes remplacent chacune le graphe complet : la dernière transaction validée gagne. Pas de fusion ni de verrouillage optimiste.
- L’application lit un snapshot du graphe distant à chaque consultation ; l’optimisation des requêtes pour de gros volumes est à venir.
- La validation SHACL couvre les règles définies, sans garantir toute cohérence métier possible.
- Les libellés utilisent `xsd:string` ; les libellés multilingues nécessiteront une évolution des shapes.
- Pas d’extraction LLM, de GraphRAG, d’interface d’administration ou de déploiement public à ce stade.

Voir [l’architecture](docs/architecture.md), [la feuille de route](docs/roadmap.md) et [les spécifications originales](docs/specifications.md).
