# Architecture de la livraison 0.2.1

## Publication

```mermaid
flowchart LR
  A[Document Turtle] --> B[Authentification API]
  B --> C[Parsing et validation SHACL]
  C -->|Violation| R[HTTP 422 et rapport RDF]
  C -->|Conforme| D[PUT Graph Store unique]
  D --> E[Fuseki : transaction TDB2]
  E --> G[Graphe publié]
  G --> H[Snapshot SPARQL CONSTRUCT]
  H --> I[API et portfolio React]
```

## Stockage Fuseki

Le dataset `/portfolio` contient un graphe nommé fixe : `urn:semantic-portfolio:published`. Le candidat complet est validé en mémoire, puis envoyé en une seule requête HTTP Graph Store `PUT /portfolio/data?graph=...`.

Fuseki/TDB2 effectue ce remplacement dans une transaction d’écriture. Les lecteurs voient un snapshot complet de l’ancien ou du nouveau graphe. Les autres graphes du dataset sont préservés. Il n’existe pas de séquence applicative `DELETE`, puis `INSERT`, susceptible d’exposer un état intermédiaire.

Chaque lecture utilise une requête SPARQL `CONSTRUCT` constante et un snapshot frais. Aucun texte utilisateur n’est interpolé dans la requête. Les opérations de filtrage et de présentation restent communes aux deux adaptateurs.

Plusieurs API peuvent partager le serveur. En cas de publications concurrentes, la dernière transaction validée gagne. Le contrat reste un remplacement complet : pas de fusion, de détection de conflit ou de garantie de lecture globale entre plusieurs requêtes API indépendantes.

Une réponse perdue après l’envoi peut masquer une transaction déjà validée. Le backend renvoie alors HTTP 503, demande de vérifier les données et ne relance jamais automatiquement l’écriture. Il ne bascule pas vers un cache ou un fichier local. Une indisponibilité de Fuseki produit également HTTP 503 en lecture.

## Démarrage et isolation

Un dataset vide est accepté, sans chargement automatique des exemples. Le graphe présent au démarrage est validé ; des données incompatibles empêchent le démarrage. Le service ne crée pas de dataset manquant.

Docker Compose attend le contrôle de santé Fuseki avant de démarrer l’API. Fuseki tourne sans privilèges, conserve TDB2 dans `fuseki_data` et ne publie aucun port hôte. Il est isolé dans un réseau Docker interne partagé avec l’API. Dans ce réseau, le service ne demande pas d’authentification ; l’authentification des écritures et exports se fait au niveau de l’API. Ne pas exposer directement ce Fuseki sur Internet.

Pour un serveur externe, l’adaptateur accepte une authentification Basic configurée séparément de l’URL. HTTPS est nécessaire hors réseau privé. Les détails de connexion ne sont pas renvoyés dans les erreurs API.

La distribution Apache 5.3.0 est épinglée et vérifiée avec son SHA-512 officiel. La mise à jour de cette dépendance doit s’accompagner des tests d’intégration et de restauration.

## Rapports SHACL

Le validateur conserve le véritable graphe `sh:ValidationReport` produit par pySHACL. L’API peut le retourner dans le JSON ou comme fichier Turtle, conforme ou non conforme. Les erreurs antérieures à SHACL restent identifiées comme erreurs d’entrée ou de syntaxe et ne fabriquent pas de rapport SHACL.

Les rapports ne sont pas stockés sur le serveur. Leur téléchargement et l’export des données exigent le jeton d’administration.

## Compatibilité fichier

Le mode fichier conserve la validation et le remplacement atomique de la v0.1. Un seul processus et un seul écrivain restent nécessaires. Le portfolio GitHub vérifié est utilisé uniquement en l’absence de fichier persistant. Les exemples fictifs restent un jeu séparé.

La migration est explicite : démarrer la nouvelle API en mode fichier, exporter, démarrer Fuseki, puis publier la sauvegarde. Aucun volume n’est détruit ou migré implicitement.

## Sauvegarde et reprise

`GET /api/portfolio` fournit une sauvegarde logique du graphe publié. La restauration passe par `PUT /api/portfolio` et les validations normales. Cela ne sauvegarde ni les autres graphes Fuseki, ni sa configuration.

Pour une sauvegarde complète TDB2, arrêter Fuseki et copier le volume, ou utiliser les outils de sauvegarde Jena adaptés. Ne pas copier les fichiers actifs du volume comme une sauvegarde cohérente. Une seule instance Fuseki peut ouvrir un volume TDB2 donné.

Les tests CI vérifient la persistance après redémarrage réel du conteneur. Les scénarios de panne électrique, les sauvegardes planifiées, HTTPS et la restauration d’infrastructure seront traités avec la livraison de déploiement.

## Provenance GitHub

Le contenu initial est issu d’une revue manuelle de quatre dépôts publics. Les extraits justificatifs, SHA de blobs et commits sont conservés dans `data/github-sources.json`, puis transformés hors ligne en `data/portfolio.ttl`. `prov:wasDerivedFrom` relie les projets aux fichiers sources et `schema:codeRepository` au dépôt.

`ex:repositoryCreatedAt` désigne la création du dépôt, sans être réutilisé comme date du projet. Les propriétés `ex:startDate` et `ex:endDate` sont facultatives, mais leurs types et leur ordre restent contrôlés lorsqu’elles sont présentes. `ex:projectStatus` est explicite (`unknown`, `in-progress`, `completed`) et ne se déduit pas de l’absence de date de fin.

L’interface distingue les exemples (`ex:isDemo true`) des projets réels et les exercices (`ex:projectKind learning`) des autres dépôts. Les liens affichés sont limités aux URL HTTPS GitHub, sans identifiants. Les données persistantes et distantes ne sont jamais remplacées automatiquement par ce nouveau contenu initial.
