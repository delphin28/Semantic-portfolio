# Architecture de la livraison 0.1.0

## Flux des données

```mermaid
flowchart LR
  A[Document Turtle] --> B[Authentification]
  B --> C[Parsing RDFLib]
  C --> D[Validation SHACL]
  D -->|Conforme| E[Fichier RDF : remplacement atomique]
  D -->|Violation| F[HTTP 422 et rapport JSON]
  E --> G[Requêtes SPARQL internes]
  G --> H[API FastAPI]
  H --> I[Portfolio React et Cytoscape]
```

## Décisions

1. **RDFLib avant Fuseki.** Cette première livraison fonctionne sans triplestore externe. Le jeu de données est assez petit pour être interrogé en mémoire. Fuseki sera introduit avec tests d’intégration et stratégie de publication transactionnelle avant une exploitation multi-processus.
2. **Remplacement complet.** L’API publie un graphe entier validé ; il n’existe pas de fusion partielle. Le contrat évite les références manquantes créées par des mises à jour indépendantes.
3. **Publication atomique.** Le candidat est validé avant tout changement. Un fichier temporaire est écrit et synchronisé, puis remplacé sur le même système de fichiers. Le graphe en mémoire change uniquement après la réussite du remplacement.
4. **Démarrage strict.** Un fichier persistant invalide empêche le démarrage ; il n’est pas remplacé silencieusement par les exemples. Les exemples ne sont utilisés qu’en l’absence du fichier.
5. **Écritures privées.** Un jeton serveur protège validation et publication. Aucun secret n’est inclus dans le frontend. Sans configuration, les opérations sont désactivées.
6. **Accès de lecture contrôlé.** Les requêtes SPARQL sont internes et constantes. Les filtres sont comparés à des identifiants RDF ; aucun texte utilisateur n’est interpolé dans SPARQL.
7. **Données fictives explicites.** Aucune expérience professionnelle réelle n’est attribuée à l’utilisateur à partir du jeu de démonstration.

## Exploitation locale

Un volume conserve `/app/var/portfolio.ttl`. La sauvegarde consiste à copier ce fichier avec un mécanisme de snapshot ou après arrêt des écritures. Restaurer avec le service arrêté, conserver les droits de l’utilisateur UID 10001, puis redémarrer : la validation au démarrage vérifie le fichier.

Le verrou est interne au processus : un seul worker est autorisé. Les écritures externes au fichier ne sont pas prises en charge. La synchronisation du fichier protège contre les écritures partielles ; une garantie de durabilité en cas de panne électrique nécessitera aussi une synchronisation du répertoire et des tests sur le stockage cible.

## Évolutions nécessaires avant exposition publique

Reverse proxy HTTPS, stratégie de sauvegarde testée, gestion des secrets, limites de débit, authentification d’administration et isolation des traitements IA. Ces éléments seront traités avec le déploiement, selon l’environnement cible.
