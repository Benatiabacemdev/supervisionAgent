# supervisionAgent

Agent IA qui répond en langage naturel à des questions sur un VPS et sur le site qu'il héberge.

Exemples de questions :

- « Quel est l'état du VPS ? »
- « Combien de vues hier ? »
- « Quelle est la dernière question posée dans le chat ? »

> **État du projet** : l'agent fonctionne en local, en ligne de commande ou par Telegram. Les fichiers Docker sont prêts pour le déploiement sur le VPS.

## Fonctionnement

L'agent est un graphe [LangGraph](https://langchain-ai.github.io/langgraph/). Le modèle (`Qwen/Qwen4-35B-A3B` par défaut, via Hugging Face) choisit un tool, lit son résultat, puis rédige la réponse. Les échanges sont tracés dans [Langfuse](https://langfuse.com/).

```mermaid
flowchart LR
    user(["Utilisateur"]) <-->|"question / réponse"| tg["Telegram"]

    subgraph vps["VPS"]
        subgraph conteneur["Conteneur Docker"]
            bot["bot.py<br/>filtre l'utilisateur autorisé"]
            agent["Agent LangGraph<br/>main.py"]
            t1["vps_state"]
            t2["view_stat"]
            t3["chat_logs"]
        end
        sys[("CPU, RAM, disque")]
        csv[("CSV des vues")]
        logs[("Logs du chat")]
    end

    tg <--> bot
    bot <--> agent
    agent <-->|"choix du tool, rédaction"| hf["Modèle LLM<br/>Hugging Face"]
    agent -.->|"traces"| lf["Langfuse"]
    agent <--> t1
    agent <--> t2
    agent <--> t3
    t1 -->|"mesure"| sys
    t2 -->|"lecture seule"| csv
    t3 -->|"lecture seule"| logs
```

| Tool | Rôle | Paramètres |
|---|---|---|
| `vps_state` | Utilisation du CPU, de la RAM et du disque | aucun |
| `view_stat` | Vues d'un site entre deux dates incluses | `start`, `end` (AAAA-MM-JJ) |
| `chat_logs` | Questions des visiteurs et réponses du chat | `count` (10 par défaut, 50 max), `days` (une date AAAA-MM-JJ, facultatif) |

`vps_state` mesure la machine sur laquelle l'agent s'exécute : en local, ce sont donc les valeurs de ton PC.

## Installation

Prérequis : Python 3.12, un token Hugging Face et un projet Langfuse.

```powershell
git clone https://github.com/Benatiabacemdev/supervisionAgent.git
cd supervisionAgent
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Sous Linux, remplacer les deux commandes concernées par `source .venv/bin/activate` et `cp .env.example .env`.

## Configuration

Renseigner le fichier `.env`, qui ne doit jamais être commité :

| Variable | Description |
|---|---|
| `HUGGINGFACEHUB_API_TOKEN` | Token Hugging Face |
| `MODEL_ID` | Modèle Hugging Face, compatible avec les tools. `Qwen/Qwen4-35B-A3B` par défaut |
| `MODEL_PROVIDER` | Fournisseur qui exécute le modèle. `dekallm` par défaut |
| `LANGFUSE_PUBLIC_KEY` | Clé publique Langfuse |
| `LANGFUSE_SECRET_KEY` | Clé secrète Langfuse |
| `LANGFUSE_HOST` | URL de l'instance Langfuse |
| `LANGFUSE_MASK_CONTENT` | `true` (par défaut) : questions, réponses, données des tools et messages d'erreur sont masqués dans les traces. `false` : tout est envoyé à Langfuse |
| `VIEW_CSV_PATH` | Chemin du CSV des vues. Facultatif en local : `data_test/views.csv` par défaut |
| `CHAT_LOG_PATH` | Dossier des logs du chat. Facultatif en local : `data_test/logs` par défaut |
| `TELEGRAM_BOT_TOKEN` | Token du bot, donné par `@BotFather` |
| `TELEGRAM_USER_ID` | ID Telegram de la seule personne autorisée à interroger l'agent |

## Format des données

Le dossier `data_test` n'est pas versionné. Il faut donc fournir ses propres fichiers.

**Vues**, un fichier CSV avec une ligne par jour :

```csv
date,accueil,chat,humains,robots
2026-12-30,4,4,5,3
```

`accueil` + `chat` donne le total des vues. `humains` et `robots` répartissent ces mêmes vues par type de visiteur.

**Logs du chat**, un ou plusieurs fichiers `.jsonl` avec un échange par ligne :

```json
{"ts": "2026-12-15T09:09:49Z", "lang": "fr", "status": "done", "question": "...", "answer": "..."}
```

`ts` est en UTC ; les dates sont affichées à l'heure de Paris.

## Utilisation

```powershell
python main.py
```

La question posée se modifie à la fin de `main.py`. Depuis un autre script :

```python
from main import repondre

print(repondre("Combien de vues sur les 7 derniers jours ?"))
```

`repondre()` renvoie toujours un texte, même si le modèle est indisponible ou si un fichier est absent. Le détail des erreurs est écrit dans les logs.

### Telegram

```powershell
python bot.py
```

Au premier lancement, laisser `TELEGRAM_USER_ID` vide et envoyer `/start` au bot : il répond avec l'ID à reporter dans `.env`. Relancer ensuite le bot.

Ne lancer qu'une seule instance à la fois. Chaque message est traité seul, sans mémoire des précédents.

## Déploiement sur le VPS

Le conteneur lit les données d'un site en lecture seule :

| Donnée | Sur le VPS | Dans le conteneur |
|---|---|---|
| Vues | dossier `SITE_DATA_DIR`, qui contient `page-views.csv` | `/data/stats` |
| Logs du chat | volume Docker `SITE_LOGS_VOLUME` | `/data/chat-logs` |

Dans le dossier du projet, créer le `.env` du VPS et y ajouter l'emplacement des données sur le VPS, puis les chemins vus depuis le conteneur :

```
SITE_DATA_DIR=/chemin/vers/le/dossier/du/csv
SITE_LOGS_VOLUME=nom_du_volume_des_logs
VIEW_CSV_PATH=/data/stats/page-views.csv
CHAT_LOG_PATH=/data/chat-logs
```

Puis lancer le bot :

```bash
docker compose up --build -d
docker compose logs -f
```

Arrêter d'abord le bot s'il tourne ailleurs : Telegram n'accepte qu'une instance à la fois.

## Tests

```powershell
python -m pytest
```

Les tests n'appellent pas le modèle et n'envoient pas de trace à Langfuse. Ils passent sans clés d'API ni données locales.

## Structure

| Fichier | Contenu |
|---|---|
| `main.py` | Graphe, prompt système, gestion des erreurs et `repondre()` |
| `bot.py` | Accès par Telegram |
| `tools.py` | Tools exposés au modèle |
| `services.py` | Lecture du CSV, des logs et de l'état du système |
| `traces.py` | Traces Langfuse et masquage de leur contenu |
| `state.py` | État du graphe |
| `config.py` | Modèle et chemins des données, lus depuis `.env` |
| `Dockerfile`, `docker-compose.yml` | Déploiement sur le VPS |
| `tests/` | Tests |

## Confidentialité

Les conversations des visiteurs lues par `chat_logs` sont envoyées à Hugging Face, ainsi qu'à Telegram si le bot est utilisé. Langfuse ne les reçoit que si `LANGFUSE_MASK_CONTENT=false` : par défaut, il reçoit seulement les informations techniques (durées, tools appelés, modèle, tokens).
