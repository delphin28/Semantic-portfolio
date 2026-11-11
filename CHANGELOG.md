# Changelog

## 0.2.1 — 2026-11-11

- Quatre projets GitHub publics vérifiés remplacent les exemples au premier démarrage du mode fichier.
- Fiches avec dépôt, sources liées à une révision et distinction des tutoriels/TP.
- Manifeste de preuves et construction RDF hors ligne avec validation SHACL.
- Dates de projet facultatives, statut explicite et date de création du dépôt séparée.
- Provenance dans l’API et le graphe ; exemples fictifs conservés comme fixtures identifiées.
- Données persistantes existantes préservées, publication Fuseki toujours explicite.

## 0.2.0 — 2026-11-11

- Adaptateur Fuseki avec publication transactionnelle TDB2 dans un graphe nommé dédié.
- Lectures partagées sans cache local et erreurs de stockage HTTP 503 sans relance implicite.
- Rapports SHACL Turtle exportables, conformes ou non conformes, distincts des erreurs de parsing.
- Export RDF authentifié et script de publication, export et rapport.
- Docker Compose avec Fuseki privé, volume persistant et contrôle de santé ; mode fichier conservé.
- Tests sur un vrai Fuseki : remplacement, rejet, concurrence, indépendance des graphes et redémarrage.
- Procédure de migration depuis la v0.1 et documentation des sauvegardes.

## 0.1.0 — 2026-11-11

- Portfolio React/TypeScript avec graphe Cytoscape, filtres, fiches et présentation mobile.
- API de consultation des projets, compétences et relations.
- Ontologie RDF et contraintes SHACL, jeu de données explicitement fictif.
- Validation authentifiée et remplacement atomique du graphe persistant.
- Tests couvrant rejet des données invalides, authentification, persistance et échec disque.
- Configuration Docker Compose, dépendances figées et workflow GitHub Actions.
- Documentation d’architecture et feuille de route versionnée.
