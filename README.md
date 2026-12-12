# Assistant d'échecs : un agent IA pour apprendre les ouvertures

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1.2-1C3C3C?logo=langgraph&logoColor=white)
![Milvus](https://img.shields.io/badge/Milvus-2.4-00A1EA)
![Mistral AI](https://img.shields.io/badge/Mistral_AI-Nemo-FA520F?logo=mistralai&logoColor=white)
![Stockfish](https://img.shields.io/badge/Stockfish-moteur_d'échecs-769656)
![Angular](https://img.shields.io/badge/Angular-17-DD0031?logo=angular&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

Application qui aide un joueur à **progresser sur les ouvertures d'échecs**. À chaque coup
joué sur l'échiquier, un agent IA analyse la position : il propose les coups des maîtres,
l'avis d'un moteur d'échecs, une courte explication et des vidéos pour aller plus loin.

> Projet 13 de la formation **AI Engineer** d'OpenClassrooms : « Mettez en place un
> Agent IA ».
> Le scénario (mission pour la Fédération Française des Échecs) est pédagogique.

## Sommaire

- [Contexte](#contexte)
- [Résultats](#résultats)
- [Architecture](#architecture)
- [Démarche](#démarche)
- [Structure du projet](#structure-du-projet)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Tests](#tests)
- [Limites](#limites)
- [Pistes d'amélioration](#pistes-damélioration)

## Contexte

La Fédération souhaite aider ses jeunes espoirs à préparer les championnats d'Europe. La
mission consiste à :

1. **Développer** une première version de l'agent, utilisable depuis un échiquier interactif.
2. **Étudier** la faisabilité d'un second système, capable de retrouver dans une vidéo le
   moment exact où une position apparaît. Cette partie est une étude, sans développement.

## Résultats

L'application réunit cinq sources d'aide sur un même écran :

| Aide proposée au joueur                 | Source                         |
| --------------------------------------- | ------------------------------ |
| Coups joués par les maîtres et résultats | Lichess                       |
| Évaluation de la position, meilleur coup | Stockfish                     |
| Articles sur les ouvertures             | Wikichess, cherchés dans Milvus |
| Explication courte en français          | Mistral, à partir des articles |
| Vidéos explicatives                     | YouTube                        |

La recherche d'articles a été évaluée sur 27 noms d'ouvertures et de variantes, parmi 50
extraits :

| Mesure                                                     | Résultat  |
| ---------------------------------------------------------- | --------- |
| Le premier extrait porte sur la bonne ouverture            | **100 %** |
| Extraits de la bonne ouverture retrouvés dans les 5 premiers | **75 %** |
| Qualité du classement des 5 premiers (NDCG, maximum 1)     | **0,91**  |

Ces scores sont à lire avec prudence : le test est simple, car chaque question contient le
nom de l'ouverture cherchée. Le détail est dans
[`rapport_rag.json`](backend/rapport_rag.json).

## Architecture

![Schéma d'architecture de l'application](docs/Architecture.png)

À chaque coup, l'agent suit ce parcours :

```mermaid
flowchart LR
    P[Position jouée] --> L[Lichess<br/>coups des maîtres]
    P --> S[Stockfish<br/>évaluation]
    L --> D{Ouverture<br/>reconnue ?}
    D -- oui --> W[Wikichess<br/>recherche d'articles]
    W --> Y[YouTube<br/>recherche de vidéos]
    Y --> M[Mistral<br/>explication]
    D -- non --> F[Stockfish seul]
```

Les étapes s'affichent en direct dans l'interface, ce qui permet de voir comment l'agent
construit sa réponse.

## Démarche

### 1. Comprendre la position

La position est transmise à l'agent en notation FEN, un format texte standard aux échecs.
Elle est contrôlée avant toute analyse. Lichess et Stockfish travaillent en parallèle : le
joueur peut ainsi comparer les habitudes des maîtres et l'avis du moteur.

### 2. Expliquer l'ouverture

Neuf articles de Wikichess sont découpés en extraits et rangés dans Milvus, une base conçue
pour la recherche par le sens. Mistral rédige ensuite trois phrases au plus, avec l'idée de
l'ouverture, un plan et un piège à éviter. Il a pour consigne de s'appuyer uniquement sur
les extraits et de le dire s'ils ne suffisent pas.

### 3. Rester utile en cas de panne

Chaque service a un délai maximal. Si l'un d'eux ne répond pas, l'application affiche
l'erreur et continue avec les autres :

| Service en panne | Ce qui reste disponible                         |
| ---------------- | ----------------------------------------------- |
| Lichess          | l'évaluation de Stockfish                       |
| Stockfish        | les coups des maîtres, l'explication, les vidéos |
| Milvus           | les coups des maîtres et l'évaluation           |
| YouTube          | tout, sauf les vidéos                           |
| Mistral          | tout, sauf l'explication                        |

### 4. Étudier la recherche dans les vidéos

Le système étudié analyserait les images des vidéos pour reconnaître l'échiquier, puis
donnerait à l'agent un lien vers le bon passage grâce à un serveur MCP.

| Point étudié          | Conclusion                                                       |
| --------------------- | ---------------------------------------------------------------- |
| Faisabilité           | possible, plus simple avec un échiquier affiché à l'écran qu'avec un échiquier filmé |
| Développement estimé  | 35 à 43 jours, soit 18 000 à 26 000 €                            |
| Principal coût ensuite | la maintenance, 1 à 2 jours par mois                            |
| Recommandation        | commencer par exploiter les chapitres des vidéos, presque sans coût, puis faire un essai technique |

Le document complet, avec les risques et le schéma technique, est dans
l'[étude de faisabilité](docs/etude_faisabilite_analyse_video.md).

## Structure du projet

```text
├── backend/
│   ├── app/
│   │   ├── routers/          # Routes de l'API
│   │   ├── services/         # Agent, Lichess, Stockfish, Milvus, YouTube, Mistral
│   │   └── data/wikichess/   # Les neuf articles sur les ouvertures
│   ├── scripts/              # Indexation des articles et évaluation
│   ├── tests/
│   └── rapport_rag.json      # Résultats de l'évaluation
├── frontend/                 # Interface Angular avec l'échiquier
├── docs/                     # Schéma d'architecture et étude de faisabilité
└── docker-compose.yml
```

## Installation

Prérequis : Docker, et les clés des services utilisés.

| Variable          | Utilité                                                                        |
| ----------------- | ------------------------------------------------------------------------------ |
| `LICHESS_TOKEN`   | [Jeton Lichess](https://lichess.org/account/oauth/token), pour reconnaître les ouvertures |
| `MISTRAL_API_KEY` | [Clé Mistral](https://console.mistral.ai/api-keys), pour l'explication         |
| `YOUTUBE_API_KEY` | [Clé YouTube Data v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com), pour les vidéos |

```bash
git clone https://github.com/Christophe-Ringot/OC_P13_Agent_Echecs.git
cd OC_P13_Agent_Echecs
cp .env.example .env          # puis renseigner les clés
docker compose up -d --build
```

Au premier lancement, indexer les articles pour que l'agent puisse expliquer les ouvertures :

```bash
docker compose exec backend python scripts/ingest_wikichess.py --reset
```

## Utilisation

Ouvrir <http://localhost:4200> et jouer un coup. Il est aussi possible de coller une
position au format FEN, ou de cliquer sur un coup suggéré pour le jouer.

La documentation de l'API est sur <http://localhost:8000/docs>. Les routes principales
commencent par `/api/v1` :

| Route                       | Rôle                                        |
| --------------------------- | ------------------------------------------- |
| `GET /agent/stream`         | Analyse complète, étape par étape           |
| `GET /agent/{fen}`          | Analyse complète, en une seule réponse      |
| `POST /agent/answer/stream` | Explication rédigée par Mistral             |
| `GET /moves/{fen}`          | Coups des maîtres                           |
| `GET /evaluate/{fen}`       | Évaluation de Stockfish                     |
| `GET /vector-search`        | Recherche dans les articles                 |
| `GET /videos/{opening}`     | Recherche de vidéos                         |

Pour relancer l'évaluation de la recherche :

```bash
docker compose exec backend python scripts/evaluate_rag.py --k-values 1,3,5 --json rapport_rag.json
```

## Tests

Les 37 tests couvrent l'API, le parcours de l'agent et la gestion des pannes. Les services
externes sont simulés, aucune clé n'est donc nécessaire :

```bash
docker compose exec backend pytest
```

## Limites

- **Variantes sans article** : l'agent cherche un article portant exactement le nom donné par
  Lichess. « Sicilian Defense » est trouvé, mais pas « Sicilian Defense: Najdorf Variation ».
- **Peu d'ouvertures expliquées** : la base contient neuf articles, certains très courts.
- **Évaluation partielle** : seule la recherche d'articles est mesurée. La qualité des
  explications et le choix des vidéos ne le sont pas.
- **Vidéos générales** : elles portent sur l'ouverture, pas sur la position exacte.
- **MongoDB non utilisé** : cette base était prévue dans la mission. Elle a été mise de côté
  pour se concentrer sur l'agent, aucune partie n'est donc enregistrée.
- **Usage local** : l'application est une démonstration, sans compte utilisateur.

## Pistes d'amélioration

- Relier chaque variante à l'article de son ouverture principale.
- Ajouter des articles et évaluer les explications avec des joueurs.
- Enregistrer les parties dans MongoDB pour suivre les progrès du joueur.
- Réessayer automatiquement lorsqu'un service est indisponible un court instant.
- Utiliser les chapitres des vidéos pour mener le joueur au bon passage.

## Auteur

**Christophe Ringot** : [GitHub](https://github.com/Christophe-Ringot) ·
[Hugging Face](https://huggingface.co/christophe-ringot)
