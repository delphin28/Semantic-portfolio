# Dossier d'Architecture & Cahier des Charges
## Portfolio Basé sur les Graphes de Connaissances, l'IA et l'Assurance Qualité

**Nom du Projet :** Semantic Portfolio & Knowledge-Driven AI Pipeline  
**Version :** 1.0 — Document Majeur Récapitulatif  
**Auteur :** Architecture Sémantique & DevOps  

---

## Table des Matières
1. [Vision & Modèle d'Architecture](#1-vision--modèle-darchitecture)
2. [Les 3 Piliers Technologiques](#2-les-3-piliers-technologiques)
3. [Cahier des Charges Fonctionnel](#3-cahier-des-charges-fonctionnel)
4. [Spécification Détaillée des 5 Modules](#4-spécification-détaillée-des-5-modules)
5. [Modélisation Ontologique (Turtle)](#5-modélisation-ontologique-turtle)
6. [Pipeline d'Assurance Qualité (QA & SHACL)](#6-pipeline-dassurance-qualité-qa--shacl)
7. [Stratégie IA / Machine Learning](#7-stratégie-ia--machine-learning)
8. [Infrastructure-as-Code & Déploiement (Terraform & Docker)](#8-infrastructure-as-code--déploiement-terraform--docker)
9. [Feuille de Route & Jalons de Développement](#9-feuille-de-route--jalons-de-développement)

---

## 1. Vision & Modèle d'Architecture

### 1.1 Contexte & Ambition
Les portfolios professionnels traditionnels sont des sites vitrines statiques ou des documents linéaires (PDF/Markdown) qui présentent des compétences et des projets de manière isolée. 

Ce projet vise à concevoir un **portfolio dynamique et intelligent structuré sous la forme d'un Graphe de Connaissances (Knowledge Graph - KG)**. L'application extrait automatiquement les entités et relations à partir de textes bruts (descriptifs de projets, CV, retours d'expériences), valide la conformité sémantique via des pipelines de tests automatisés, et offre une interface d'exploration dynamique couplée à un chatbot **GraphRAG**.

### 1.2 Architecture Globale du Flux de Données

```
[Texte Brut / CV / Projets]
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│ 1. LLM Fine-tuné (Extraction Turtle / NER & RE)         │
└───────────────────────────┬─────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│ 2. Pipeline QA & Validation Sémantique (RDF / SHACL)    │
└───────────────────────────┬─────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│ 3. Entity Resolution & External Linking (Wikidata/sBERT)│
└───────────────────────────┬─────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│ 4. Triplestore RDF & Graph ML (Node2Vec / GNN)          │
└───────────────────────────┬─────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────┐
│ 5. Frontend Portfolio & Moteur GraphRAG (Chat / Visual) │
└─────────────────────────────────────────────────────────┘
```

---

## 2. Les 3 Piliers Technologiques

| Pilier | Rôle dans le Projet | Outils Clés |
| :--- | :--- | :--- |
| **Knowledge Graphs & Web Sémantique** | Définition de l'ontologie, modélisation RDF, stockage Triplestore et requêtage SPARQL. | RDFlib, FOAF, Schema.org, Apache Jena Fuseki / Oxigraph, SPARQL |
| **IA & Machine Learning** | Fine-tuning pour l'extraction de triplets, désambiguïsation d'entités, Graph ML (Node2Vec) et moteur GraphRAG. | PyTorch, Hugging Face, Qwen/Llama, Sentence-BERT, PyTorch Geometric |
| **QA / Software Eng. / DevOps** | Validation SHACL, métriques d'évaluation LLM ($F_1$-score), tests CI/CD, conteneurisation et IaC. | pyshacl, Pytest, Docker Compose, Terraform, GitHub Actions, Caddy |

---

## 3. Cahier des Charges Fonctionnel

### 3.1 Objectifs Principaux
1. **Prouver la compétence par la réalisation :** Le portfolio est lui-même une démonstration technique des savoir-faire en IA, Data et Ingénierie.
2. **Qualité des données garantie :** Aucune donnée incohérente, mal formée ou orpheline ne peut entrer dans le Triplestore grâce aux validations automatisées.
3. **Exploration Hybride :** Permettre aux visiteurs de naviguer visuellement dans le graphe ou de l'interroger en langage naturel.
4. **Reproductibilité d'infrastructure :** L'ensemble du système doit pouvoir être déployé en une commande via Terraform et Docker Compose.

---

## 4. Spécification Détaillée des 5 Modules

### Module 1 : Extraction NLU & Fine-Tuning LLM
* **Fonctionnalité :** Conversion de texte libre en triplets RDF/Turtle.
* **Technique :** LLM compact (Qwen 2.5 7B ou Llama 3.1 8B) fine-tuné avec LoRA/QLoRA sur un dataset d'extraction de triplets RDF (`NER` + `Relation Extraction`).
* **Qualité :** Calcul automatisé des métriques de Précision, Rappel et $F_1$-score lors de l'ingestion par comparaison avec un dataset de test annoté (*Ground Truth*).

### Module 2 : Pipeline de Validation Sémantique & QA
* **Validation Syntaxique :** Vérification du parsing Turtle via `rdflib`.
* **Validation SHACL :** Contrôle de conformité métier via des règles prédéfinies (`shapes.ttl`).
* **Rapport de Validation :** Génération d'un rapport `shacl:ValidationReport`. Rejet automatique et log des erreurs en cas de violation.

### Module 3 : Entity Resolution & Entity Linking
* **Dédoublonnage Interne :** Utilisation de Sentence-BERT (Bi-Encoder / Cross-Encoder) pour calculer la similarité vectorielle et fusionner les synonymes (ex: `"TS"` $\rightarrow$ `ex:skill/typescript`).
* **Alignement Wikidata :** Connexion aux URIs universelles Wikidata (ex: `ex:skill/typescript owl:sameAs wd:Q2407`) via l'API SPARQL externe.

### Module 4 : Triplestore & Graph ML
* **Triplestore :** Apache Jena Fuseki ou Oxigraph exposant un endpoint HTTP SPARQL 1.1 sécurisé.
* **Graph ML :** Algorithmes **Node2Vec** ou **GCN** (Graph Convolutional Networks) pour calculer des représentations vectorielles dépendantes de la topologie du graphe et effectuer de la prédiction de liens (*Link Prediction*).

### Module 5 : Portfolio Frontend & Moteur GraphRAG
* **Visualisation Interactive :** Visualisation dynamique des nœuds et des liens avec **Cytoscape.js** ou **Vis-network**.
* **Chatbot GraphRAG :**
  1. *Vector Search :* Recherche sémantique sur les résumés de projets.
  2. *Text-to-SPARQL :* Traduction de la question en requête SPARQL.
  3. *Context Augmentation :* Fusion des résultats vectoriels et structurés pour alimenter le LLM de réponse.

---

## 5. Modélisation Ontologique (Turtle)

```turtle
@prefix ex: <http://example.org/portfolio/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix schema: <https://schema.org/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

# Classes Principales
ex:Project a rdfs:Class ; rdfs:subClassOf schema:ResearchProject .
ex:Skill a rdfs:Class ; rdfs:subClassOf schema:DefinedTerm .
ex:Company a rdfs:Class ; rdfs:subClassOf foaf:Organization .
ex:Role a rdfs:Class .

# Propriétés Principales
ex:usesSkill a rdfs:Property ; rdfs:domain ex:Project ; rdfs:range ex:Skill .
ex:realizedFor a rdfs:Property ; rdfs:domain ex:Project ; rdfs:range ex:Company .
ex:hasRole a rdfs:Property ; rdfs:domain foaf:Person ; rdfs:range ex:Role .
ex:startDate a rdfs:Property ; rdfs:range xsd:date .
ex:endDate a rdfs:Property ; rdfs:range xsd:date .
```

---

## 6. Pipeline d'Assurance Qualité (QA & SHACL)

Exemple de fichier de contraintes SHACL (`shapes.ttl`) servant de filtre de qualité :

```turtle
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix ex: <http://example.org/portfolio/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

ex:ProjectShape a sh:NodeShape ;
    sh:targetClass ex:Project ;
    sh:property [
        sh:path rdfs:label ;
        sh:minCount 1 ;
        sh:datatype xsd:string ;
        sh:message "Un projet doit obligatoirement avoir un nom (rdfs:label)." ;
    ] ;
    sh:property [
        sh:path ex:usesSkill ;
        sh:minCount 1 ;
        sh:class ex:Skill ;
        sh:message "Un projet doit utiliser au moins une compétence (ex:Skill)." ;
    ] .
```

---

## 7. Stratégie IA / Machine Learning

1. **Phase Offline (Ingestion & Entraînement) :**
   * Fine-tuning LoRA d'un LLM sur les formats Turtle.
   * Calcul des *Node Embeddings* via Node2Vec.
   * Alignement Sentence-BERT pour l'Entity Resolution.
2. **Phase Online (Interrogation Recruteur) :**
   * Recherche hybride : Vectorielle (Embeddings) + Structurée (SPARQL).
   * Synthèse de réponse assistée par contexte structuré (GraphRAG).

---

## 8. Infrastructure-as-Code & Déploiement (Terraform & Docker)

### 8.1 Configuration Terraform (`main.tf`)

```hcl
terraform {
  required_version = ">= 1.0.0"
  required_providers {
    hcloud = {
      source  = "hetznercloud/hcloud"
      version = "~> 1.45"
    }
  }
}

variable "hcloud_token" {
  type        = string
  sensitive   = true
}

provider "hcloud" {
  token = var.hcloud_token
}

resource "hcloud_ssh_key" "default" {
  name       = "portfolio-ssh-key"
  public_key = file("~/.ssh/id_rsa.pub")
}

resource "hcloud_firewall" "portfolio_firewall" {
  name = "portfolio-firewall"

  rule {
    direction  = "in"
    protocol   = "tcp"
    port       = "22"
    source_ips = ["0.0.0.0/0", "::/0"]
  }

  rule {
    direction  = "in"
    protocol   = "tcp"
    port       = "80"
    source_ips = ["0.0.0.0/0", "::/0"]
  }

  rule {
    direction  = "in"
    protocol   = "tcp"
    port       = "443"
    source_ips = ["0.0.0.0/0", "::/0"]
  }
}

resource "hcloud_server" "portfolio_vps" {
  name         = "semantic-portfolio-vps"
  image        = "ubuntu-24.04"
  server_type  = "cpx21"
  location     = "nbg1"
  ssh_keys     = [hcloud_ssh_key.default.id]
  firewall_ids = [hcloud_firewall.portfolio_firewall.id]

  user_data = <<-EOF
              #!/bin/bash
              apt-get update
              apt-get install -y ca-certificates curl gnupg lsb-release
              mkdir -p /etc/apt/keyrings
              curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
              echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null
              apt-get update
              apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
              systemctl enable docker
              systemctl start docker
              EOF
}

output "vps_ip" {
  value = hcloud_server.portfolio_vps.ipv4_address
}
```

### 8.2 Docker Compose (`docker-compose.yml`)

```yaml
version: '3.8'

services:
  caddy:
    image: caddy:2-alpine
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile
      - caddy_data:/data
      - caddy_config:/config
    depends_on:
      - frontend
      - backend

  triplestore:
    image: stain/jena-fuseki
    restart: always
    environment:
      - ADMIN_PASSWORD=${FUSEKI_ADMIN_PASSWORD}
    volumes:
      - fuseki_data:/fuseki

  backend:
    build:
      context: ./backend
    restart: always
    environment:
      - SPARQL_ENDPOINT=http://triplestore:3030/ds/query
      - LLM_API_KEY=${LLM_API_KEY}
    depends_on:
      - triplestore

  frontend:
    build:
      context: ./frontend
    restart: always

volumes:
  fuseki_data:
  caddy_data:
  caddy_config:
```

### 8.3 Configuration Caddy (`Caddyfile`)

```caddy
mon-portfolio.com {
    handle /* {
        reverse_proxy frontend:3000
    }

    handle /api/* {
        reverse_proxy backend:8000
    }

    handle /sparql* {
        reverse_proxy triplestore:3030
    }
}
```

---

## 9. Feuille de Route & Jalons de Développement

| Phase | Jalons | Livrables |
| :--- | :--- | :--- |
| **Phase 1** | **Socle RDF & Ontologie** | Fichier `.ttl` d'ontologie, serveur Fuseki/Oxigraph local, requêtes SPARQL d'exemple. |
| **Phase 2** | **Validation QA & SHACL** | Fichier `shapes.ttl`, intégration `pyshacl` dans Pytest et pipeline CI/CD. |
| **Phase 3** | **LLM Fine-Tuning & Evaluation** | Dataset d'entraînement pour l'extraction Turtle, fine-tuning LoRA, métriques $F_1$. |
| **Phase 4** | **Entity Resolution & Graph ML** | Modèle Sentence-BERT d'alignement, scripts Node2Vec et connexion SPARQL Wikidata. |
| **Phase 5** | **Frontend & GraphRAG** | Interface Cytoscape.js, moteur hybride Text-to-SPARQL + Vector, déploiement Terraform. |
