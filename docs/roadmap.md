# Feuille de route et livraisons

Chaque livraison passe par une branche et une pull request avec critères de validation. `main` reçoit les incréments vérifiés. Versions prévues selon SemVer ; le changelog décrit uniquement les fonctions livrées.

| Version | Périmètre | Critères de réception |
| --- | --- | --- |
| 0.1.0 | Ontologie, SHACL, API, stockage local, portfolio interactif, Docker et CI | Tests de rejet et de persistance, compilation, parcours navigateur |
| 0.2.0 | Fuseki et rapports SHACL RDF exportables | Publication transactionnelle, persistance et reprise testées contre le service réel |
| 0.3.0 | Ingestion de textes par LLM et corpus annoté | Comparaison sur test indépendant ; précision, rappel, F1 et taux de conformité publiés |
| 0.4.0 | Résolution d’entités et Wikidata | Seuils évalués, provenance, annulation des fusions et cache |
| 0.5.0 | Recherche hybride et GraphRAG | Réponses sourcées, questions sans réponse et contraintes SPARQL évaluées |
| 1.0.0 | Hébergement HTTPS et infrastructure Terraform | Déploiement sur environnement vierge et restauration de sauvegarde vérifiés |

## Backlog immédiat

- Compléter le parcours personne → rôle → projet et les règles associées.
- Ajouter la provenance des données et des rapports de validation RDF téléchargeables.
- Introduire un adaptateur de stockage Fuseki, avec un service de test en CI.
- Ajouter les parcours navigateur automatisés à la CI.
- Remplacer les exemples par les contenus réels fournis par le propriétaire.

Le fine-tuning LoRA et Node2Vec/GNN feront l’objet de décisions fondées sur des résultats mesurés. Ils ne sont pas des prérequis du portfolio ou du premier moteur GraphRAG.
