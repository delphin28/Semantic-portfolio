# Projets GitHub du portfolio

Revue du 11 novembre 2026. Seuls des dépôts publics de `delphin28` sont utilisés. Leurs révisions et les extraits justificatifs sont conservés dans [le manifeste](../data/github-sources.json). Cette revue ne modifie aucun dépôt source.

| Projet | Ce que les sources établissent | Présentation retenue |
| --- | --- | --- |
| [Delph Vault](https://github.com/delphin28/delph-vault) | README détaillé, dépendances FastAPI/React, persistance PostgreSQL documentée et configuration de tests | Gestionnaire de mots de passe ; fonctionnalités décrites par le dépôt |
| [bibliotheque-app](https://github.com/delphin28/bibliotheque-app) | Modèle `Book`, tests JUnit et configuration Maven/JaCoCo ; `LibraryService.java` et workflow Maven vides | Projet partiel : modèle Java et tests, sans prétendre à un service de prêts complet |
| [DevopsTP](https://github.com/delphin28/DevopsTP) | Code Python de recherche dans les plages IPv4 AWS et commande produisant du JSON ; README de travaux pratiques | Exercice DevOps / AWS IP Lookup, sans attribuer l’exécution des tâches CodeBuild proposées |
| [Django-polls](https://github.com/delphin28/Django-polls) | README explicitement issu du tutoriel Django, modèles de questions/choix, vues de vote et Dockerfile | Projet d’apprentissage fondé sur un tutoriel, sans revendiquer la création du tutoriel original |

Les dépôts publics `playwright-Test` et `argo-cd` n’offraient pas d’implémentation au moment de la revue ; leurs noms seuls ne suffisent pas à affirmer des réalisations. Les autres dépôts de cours GitHub ne sont pas ajoutés automatiquement au portfolio.

## Règles éditoriales

- Une compétence est une technologie attestée par les fichiers cités ; aucun niveau, nombre d’années ou succès en production n’est inféré.
- L’existence d’un workflow ne prouve pas sa réussite. Aucun résultat de tests des dépôts sources n’a été exécuté ou certifié ici.
- La propriété d’un dépôt ne démontre pas une contribution exclusive. Les projets de tutoriel sont explicitement identifiés.
- Aucune entreprise, expérience professionnelle, date de début ou date de fin n’est inventée.
- Les dates de création GitHub restent des métadonnées du dépôt ; le statut des quatre projets est `unknown`.
- Les liens sources utilisent les révisions consultées, pour distinguer les preuves de futures modifications.

## Préparation de la v0.3

Le manifeste est une source de travail annotée manuellement, pas un benchmark indépendant. La prochaine étape est de définir les textes d’entrée, les triplets attendus et une séparation des jeux avant d’évaluer une extraction par LLM. Quatre projets ne suffisent pas à revendiquer une qualité générale d’extraction ou à justifier un fine-tuning.

## Publication

Le mode fichier utilise `data/portfolio.ttl` uniquement lorsqu’aucun fichier persistant n’existe. Pour un portfolio existant, exporter les données si elles doivent être conservées, puis publier explicitement le nouveau graphe :

```sh
python scripts/portfolio.py publish --file data/portfolio.ttl
```

La commande remplace l’ensemble du graphe publié après validation. Elle exige le jeton d’administration configuré dans `INGEST_TOKEN`.
