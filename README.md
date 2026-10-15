# Assistant d'échecs IA

![Angular](https://img.shields.io/badge/Angular-17-DD0031?logo=angular&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5.4-3178C6?logo=typescript&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-4-06B6D4?logo=tailwindcss&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-agent-1C3C3C)
![Milvus](https://img.shields.io/badge/Milvus-vector%20DB-00A1EA)
![Mistral AI](https://img.shields.io/badge/Mistral%20AI-LLM-FA520F)
![Stockfish](https://img.shields.io/badge/Stockfish-chess%20engine-769656)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

Cette application aide un joueur à progresser sur les ouvertures d'échecs.
Elle affiche un échiquier interactif et, à chaque coup joué, un agent
analyse la position en s'appuyant sur plusieurs sources : la théorie
d'ouverture connue (Lichess Opening Explorer), une évaluation moteur
(Stockfish), une base de connaissances sur les ouvertures interrogée par
recherche vectorielle (RAG sur des articles Wikichess) et des vidéos
pédagogiques (YouTube). Le tout est orchestré par un agent LangGraph et
restitué sous forme d'explication en langage naturel par le LLM Mistral.

## Sommaire

- [Architecture](#architecture)
- [Prérequis](#prérequis)
- [Démarrage rapide (Docker)](#démarrage-rapide-docker)
- [Configuration](#configuration)
- [Développement local sans Docker](#développement-local-sans-docker)
- [Indexation et évaluation du RAG](#indexation-et-évaluation-du-rag)
- [Tests](#tests)
- [Gestion des erreurs et résilience](#gestion-des-erreurs-et-résilience)
- [API](#api)
- [Documentation complémentaire](#documentation-complémentaire)
- [Perspectives d'évolution](#perspectives-dévolution)

## Architecture

![Schéma d'architecture de l'application](docs/Architecture.png)

Le graphe d'agent (`backend/app/services/rag_graph.py`) reçoit le FEN de la
position jouée et déroule les étapes suivantes :

1. Le nœud `lookup_opening` interroge le Lichess Opening Explorer pour savoir
   si la position appartient à la théorie connue et récupère les coups joués
   par les maîtres.
2. En parallèle, le nœud `evaluate_position` lance Stockfish pour évaluer la
   position et proposer un coup. Ce calcul est effectué systématiquement,
   y compris lorsque la position est déjà théorique : l'objectif est de
   pouvoir comparer le coup joué en théorie (statistiques de parties de
   maîtres) à l'évaluation du moteur, et ainsi mettre en évidence les cas où
   un coup pourtant « dans les livres » n'est pas le plus précis selon
   Stockfish (variantes anciennes, sacrifices positionnels, etc.).
3. Si une ouverture nommée est identifiée, l'agent poursuit sa recherche :
   `embed_query` vectorise le nom de l'ouverture avec un modèle
   `sentence-transformers` (Qwen3-Embedding), `search_milvus` recherche par
   similarité cosinus dans Milvus (filtrée sur l'ouverture identifiée) parmi
   les chunks Wikichess indexés, `search_videos` recherche des vidéos
   YouTube pertinentes, puis `format_results` trie et met en forme les
   résultats.
4. Le frontend reçoit la progression de l'agent via un flux SSE
   (`/api/v1/agent/stream`), puis demande la synthèse textuelle en streaming
   au LLM Mistral (`/api/v1/agent/answer/stream`), qui rédige une explication
   concise à partir des extraits Wikichess retrouvés.

Chaque étape peut échouer indépendamment (API externe indisponible, quota
dépassé, etc.) sans bloquer les autres : l'agent continue avec les sources
disponibles et affiche l'erreur propre à chaque étape dans la timeline
« Étapes de l'agent » du frontend. Voir
[Gestion des erreurs et résilience](#gestion-des-erreurs-et-résilience) pour
le détail des mécanismes en place.

## Prérequis

- Docker et Docker Compose
- Une clé API [Mistral](https://console.mistral.ai/api-keys) (gratuite) pour
  la synthèse RAG
- Une clé [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com)
  pour les recommandations vidéo
- (Optionnel) Un [jeton personnel Lichess](https://lichess.org/account/oauth/token)
  pour éviter les limites de requêtes anonymes sur l'Opening Explorer

## Démarrage rapide (Docker)

```bash
cp .env.example .env   # puis renseigner les clés API
docker compose up -d
```

- Frontend : http://localhost:4200
- Backend : http://localhost:8000 (docs interactives sur `/docs`)
- Milvus : `localhost:19530` (administration via Attu si besoin)

Au premier démarrage, la base vectorielle Milvus est vide : lancez le script
d'indexation (voir plus bas) avant de jouer un coup, sinon l'agent
fonctionnera mais sans le RAG Wikichess.

## Configuration

Toutes les variables sont définies dans `.env` (voir `backend/app/config.py`
pour les valeurs par défaut) :

| Variable                             | Rôle                                                    |
| ------------------------------------ | ------------------------------------------------------- |
| `MISTRAL_API_KEY`                    | Génération de la réponse RAG en langage naturel         |
| `YOUTUBE_API_KEY`                    | Recherche de vidéos pédagogiques par ouverture          |
| `LICHESS_TOKEN`                      | Jeton optionnel pour l'Opening Explorer                 |
| `STOCKFISH_PATH` / `STOCKFISH_DEPTH` | Binaire et profondeur d'analyse                         |
| `MILVUS_HOST` / `MILVUS_PORT`        | Connexion à la base vectorielle                         |
| `EMBEDDING_MODEL`                    | Modèle `sentence-transformers` utilisé pour l'embedding |
| `RAG_TOP_K`                          | Nombre de chunks Wikichess remontés par recherche       |

## Développement local sans Docker

```bash
# Backend
cd backend
python -m venv .venv && .venv/Scripts/activate  # ou source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm start   # lance tailwind:watch + ng serve en parallèle
```

Milvus (et ses dépendances etcd/minio) doivent tourner quelque part
(localement via `docker compose up -d etcd minio milvus`, ou un cluster
distant) ; ajustez `MILVUS_HOST`/`MILVUS_PORT` en conséquence.

## Indexation et évaluation du RAG

```bash
cd backend

# Indexer (ou ré-indexer) les articles Wikichess dans Milvus
python scripts/ingest_wikichess.py --reset

# Évaluer la qualité de la recherche vectorielle (Hit@K, Recall@K, NDCG@K, MRR)
python scripts/evaluate_rag.py --k-values 1,3,5 --json rapport_rag.json
```

Le jeu d'évaluation (`scripts/rag_eval_dataset.json`) associe des requêtes
(noms d'ouvertures et de variantes) à l'article Wikichess attendu. Voir
[docs/rag_recall_improvements.md](docs/rag_recall_improvements.md) pour le
détail des optimisations appliquées à la recherche vectorielle et leur impact
mesuré sur ce jeu d'évaluation.

Un échantillon de 9 articles Wikichess (Sicilienne, Ruy Lopez, Gambit Dame,
Est-indienne, etc.) est fourni dans
[backend/app/data/wikichess](backend/app/data/wikichess) afin que
l'indexation dans Milvus soit reproductible sans dépendre d'un accès réseau à
Wikichess : `python scripts/ingest_wikichess.py --reset` suffit à repeupler la
collection à partir de ces fichiers.

## Tests

```bash
cd backend
pip install -r requirements.txt
pytest
```

La suite (`backend/tests/`) couvre :

- des **tests unitaires** sur les fonctions pures et les services isolés :
  validation de FEN (`chess_utils`), découpage en chunks (`chunking`),
  métriques de RAG (`rag_metrics`), normalisation des réponses Lichess et
  gestion des erreurs Stockfish (mocks HTTP/moteur, aucun appel réseau ou
  binaire requis)
- des **tests d'intégration** sur le graphe LangGraph (`test_rag_graph.py`) :
  le graphe complet est exécuté avec de faux services pour vérifier le
  parallélisme Lichess/Stockfish, le routage conditionnel vers la branche RAG
  et la dégradation gracieuse quand un service est indisponible
- des **tests d'intégration HTTP** (`test_routers_*.py`) via le `TestClient`
  FastAPI : codes de statut (422, 502, 503) et forme des réponses JSON pour
  les principaux endpoints, services externes remplacés par des doublures.

## Gestion des erreurs et résilience

Chaque service externe est isolé derrière une exception dédiée
(`LichessError`, `EngineError`, `VectorStoreError`, `EmbeddingError`,
`YoutubeError`, `RagAnswerError`) et un mécanisme de repli déjà en place :

| Service      | Panne simulée                                     | Comportement actuel                                                                                                                                                                                         |
| ------------ | ------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Lichess      | timeout, 401 (jeton manquant), 429 (quota), 5xx   | Le nœud `lookup_opening` capture l'erreur, renvoie `theoretical=false` et continue le graphe ; l'agent bascule alors en mode « hors théorie » (Stockfish seul, pas de branche RAG)                          |
| Stockfish    | binaire introuvable, calcul trop long, FEN rejeté | Le nœud `evaluate_position` capture l'erreur et renvoie `evaluation=null` ; l'analyse d'ouverture et le RAG restent disponibles                                                                             |
| Milvus       | connexion impossible, collection absente          | `VectorStoreError` remonte jusqu'au endpoint (`503`) car sans Wikichess il n'y a pas de RAG à servir ; en streaming SSE, l'étape `search_milvus` est simplement affichée en erreur sans interrompre le flux |
| YouTube      | clé API absente, quota dépassé (403), timeout     | Le nœud `search_videos` capture l'erreur et renvoie une liste de vidéos vide ; l'explication textuelle est toujours générée sans les vidéos                                                                 |
| Mistral(LLM) | clé API absente, erreur API                       | `RagAnswerError` est renvoyée comme évènement SSE `llm_error` ; les sources (Wikichess/vidéos) déjà récupérées restent affichées côté frontend                                                              |

Chaque appel réseau a par ailleurs un timeout explicite configurable
(`LICHESS_TIMEOUT`, `STOCKFISH_TIMEOUT`, `MILVUS_TIMEOUT`,
`YOUTUBE_TIMEOUT`, `MISTRAL_TIMEOUT`), ce qui évite qu'une dépendance lente
ne bloque indéfiniment une requête.

Pistes d'amélioration non implémentées à ce stade, mais identifiées :

- **Retries avec backoff** sur les erreurs transitoires (timeout, 5xx) avant
  d'abandonner le nœud, pour absorber les indisponibilités courtes.
- **Cache de dernière réponse valide** (ex. dernière évaluation Stockfish ou
  derniers résultats Lichess pour une position courante) afin de continuer à
  afficher une information utile même si le service est down au moment de la
  requête.
- **Circuit breaker** par service pour éviter de marteler une API en panne
  prolongée (YouTube/Lichess) et échouer plus vite côté agent.

## API

Principaux endpoints exposés sous `/api/v1` (documentation interactive
complète sur `/docs`) :

| Endpoint                    | Description                                                                      |
| --------------------------- | -------------------------------------------------------------------------------- |
| `GET /agent/stream?fen=...` | Flux SSE de l'analyse complète d'une position (théorie, évaluation, RAG, vidéos) |
| `GET /agent/{fen}`          | Équivalent non streamé de l'analyse complète                                     |
| `POST /agent/answer/stream` | Synthèse LLM en streaming à partir de résultats RAG déjà récupérés               |
| `GET /moves/{fen}`          | Théorie d'ouverture (Lichess Explorer) pour une position                         |
| `GET /evaluate/{fen}`       | Évaluation Stockfish d'une position                                              |
| `GET /vector-search`        | Recherche vectorielle brute (sans filtre d'ouverture) dans Wikichess             |
| `GET /videos/{opening}`     | Recherche de vidéos YouTube pour une ouverture                                   |

## Documentation complémentaire

- [docs/rag_recall_improvements.md](docs/rag_recall_improvements.md) détaille
  les optimisations apportées à la recherche vectorielle ainsi que les
  mesures avant/après.
- [docs/etude_faisabilite_analyse_video.md](docs/etude_faisabilite_analyse_video.md)
  est une étude de faisabilité (conception uniquement, non implémentée) sur un
  système de recherche de position exacte dans les vidéos : extraction de
  frames, détection d'échiquier, conversion en FEN par vision par ordinateur,
  et exposition via un serveur MCP.

## Perspectives d'évolution

- **Historique en base documentaire (MongoDB)** : MongoDB n'est pas utilisé
  dans la version actuelle. Il aurait pu servir à persister l'historique des
  parties analysées et les réponses déjà générées par l'agent (FEN jouée,
  théorie trouvée, évaluation Stockfish, extraits RAG retenus, réponse LLM),
  pour par exemple retrouver l'analyse d'une position déjà vue sans
  re-solliciter Lichess/Stockfish/Mistral, ou proposer un suivi de
  progression au joueur sur plusieurs sessions. Ce choix a été volontairement
  mis de côté pour concentrer l'effort sur les fonctionnalités principales
  demandées (orchestration de l'agent, RAG Wikichess, intégration Stockfish
  et Lichess) ; l'ajout d'un historique persistant reste une évolution
  naturelle si le produit devait suivre un joueur dans la durée.
- **Résilience accrue** : retries avec backoff, cache de dernière réponse
  valide et circuit breaker par service externe (voir
  [Gestion des erreurs et résilience](#gestion-des-erreurs-et-résilience)).
- **Analyse vidéo** : voir
  [docs/etude_faisabilite_analyse_video.md](docs/etude_faisabilite_analyse_video.md)
  pour la piste d'extraction de position exacte dans une vidéo YouTube.
