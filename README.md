# MEDIAI — Système Multi-Agents d'Orientation Clinique

> **Projet académique** — Outil d'orientation clinique préliminaire basé sur une architecture multi-agents.  
> Ce système ne remplace pas une consultation médicale professionnelle.

---

## Table des matières

1. [Aperçu du projet](#aperçu-du-projet)
2. [Architecture technique](#architecture-technique)
3. [Stack technologique](#stack-technologique)
4. [Structure du projet](#structure-du-projet)
5. [Workflow multi-agents](#workflow-multi-agents)
6. [Installation](#installation)
7. [Lancement](#lancement)
8. [API — Documentation des routes](#api--documentation-des-routes)
9. [Serveur MCP — Outils médicaux](#serveur-mcp--outils-médicaux)
10. [Interface Frontend](#interface-frontend)
11. [Cas de test](#cas-de-test)
12. [Captures d'écran](#captures-décran)
13. [Fonctionnalités implémentées](#fonctionnalités-implémentées)
14. [Mention légale](#mention-légale)

---

## Aperçu du projet

MEDIAI est un système d'orientation clinique préliminaire construit autour d'une architecture **multi-agents LangGraph**. Il simule un parcours de consultation numérique en trois phases :

1. **Phase diagnostic** — Un agent pose 5 questions ciblées au patient via un tool `ask_patient`, analyse les symptômes par pattern-matching et détecte les red flags médicaux via le serveur MCP.
2. **Phase Human-in-the-Loop** — Le workflow s'interrompt (via `interrupt_before` de LangGraph) pour soumettre la synthèse à un médecin superviseur humain, qui valide ou rejette l'orientation.
3. **Phase rapport** — Un agent génère un rapport clinique structuré intégrant les recommandations des outils MCP, la note du médecin et la mention légale obligatoire.

---

## Architecture technique

```
┌─────────────────────────────────────────────────────────────────┐
│                       Frontend Streamlit                        │
│                  (MEDIAI Night Clinic UI)                       │
│   Écran 1 : Accueil / Saisie patient                           │
│   Écran 2 : Consultation (chat 5 questions)                     │
│   Écran 3 : Validation médecin (Human-in-the-Loop)             │
│   Écran 4 : Rapport final + export TXT                         │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTP REST
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    API FastAPI  :8000                           │
│   POST /consultation/start      GET /health                    │
│   POST /consultation/{id}/answer                               │
│   POST /consultation/{id}/resume  (physician approve/reject)   │
│   GET  /consultation/{id}/report                               │
└──────────────────────────┬──────────────────────────────────────┘
                           │ LangGraph StateGraph
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│               Graphe LangGraph (MedicalState)                  │
│                                                                 │
│  START ──► Supervisor ──► DiagnosticAgent (×5 questions)       │
│                │                                                │
│                ▼                                                │
│           Supervisor ──► [INTERRUPTION] PhysicianReview        │
│                │                                                │
│                ▼                                                │
│           Supervisor ──► ReportAgent ──► END                   │
└──────────────────────────┬──────────────────────────────────────┘
                           │ stdio JSON-RPC (MCP)
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│              Serveur MCP — medical-tools                       │
│   check_red_flags          get_medical_guidelines              │
│   generate_interim_care_plan   assess_severity                 │
│   get_emergency_contacts                                        │
└─────────────────────────────────────────────────────────────────┘
```

![Architecture MEDIAI](screenshots/architecture.png)

---

## Stack technologique

| Composant | Technologie | Rôle |
|-----------|------------|------|
| Orchestration agents | **LangGraph** `≥1.1.10` | Graphe d'état, Human-in-the-Loop, `interrupt_before` |
| Agents / Tools | **LangChain** `≥1.2.17` | Tools `ask_patient`, `recommend_interim_care` |
| API Backend | **FastAPI** `≥0.136.1` + **Uvicorn** | Routes REST, CORS, état en mémoire |
| LLM local | **Ollama** + `qwen2.5:7b` | Génération des questions et du rapport |
| Protocole outils | **MCP** `≥1.27.0` (FastMCP) | Serveur d'outils médicaux via stdio |
| Frontend | **Streamlit** `≥1.57.0` | Interface de consultation Night Clinic |
| Modèles de données | **Pydantic** `≥2.13.3` | Validation des requêtes API |
| Gestion dépendances | **uv** | Lockfile reproductible (`uv.lock`) |

---

## Structure du projet

```
medical_multi_agent/
├── backend/
│   └── app/
│       ├── state.py               # MedicalState — état partagé LangGraph (TypedDict)
│       ├── graph.py               # create_medical_graph() + build_graph() pour LangGraph Studio
│       ├── llm.py                 # Connexion LLM Ollama (qwen2.5:7b)
│       ├── api.py                 # API FastAPI — routes REST, logique de session
│       ├── nodes/
│       │   ├── supervisor.py      # Supervisor — routage conditionnel du workflow
│       │   ├── diagnostic_agent.py # DiagnosticAgent — 5 questions + synthèse symptomatique
│       │   ├── physician_review.py # PhysicianReview — nœud Human-in-the-Loop
│       │   └── report_agent.py    # ReportAgent — rapport clinique structuré
│       └── tools/
│           ├── patient_tools.py   # Tool ask_patient, collect_answer
│           ├── care_tools.py      # Tool recommend_interim_care, generate_clinical_summary
│           └── mcp_client.py      # Client MCP avec fallback local
├── mcp_server/
│   └── server.py                  # Serveur MCP FastMCP — 5 outils médicaux
├── frontend/
│   └── app.py                     # Interface Streamlit — 4 écrans
├── screenshots/                   # Captures d'écran de l'interface
│   ├── architecture.png           # Diagramme d'architecture
│   ├── 01_accueil.png
│   ├── 02_formulaire.png
│   ├── 03_consultation.png
│   ├── 04_medecin_haut.png
│   ├── 04_medecin_bas.png
│   ├── 05_rapport_haut.png
│   └── 05_rapport_bas.png
├── langgraph.json                  # Configuration LangGraph Studio (build_graph)
├── pyproject.toml                  # Dépendances + métadonnées
├── uv.lock                         # Lockfile reproductible uv
├── launch.bat                      # Script de lancement tout-en-un (Windows)
├── main.py                         # Point d'entrée alternatif
├── .gitignore                      # Exclusions Git (.venv, __pycache__, .env)
└── README.md
```

---

## Workflow multi-agents

### Les 4 agents et leurs responsabilités

**Supervisor** — Orchestre l'ensemble du workflow. À chaque étape, il lit l'état (`MedicalState`) et décide via des `conditional_edges` vers quel agent router : `diagnostic`, `physician_review`, `report`, ou `END`.

**DiagnosticAgent** — Pose 5 questions progressives au patient via le tool `ask_patient`. À chaque réponse il enrichit l'état partagé. Après la 5ème réponse, il analyse les symptômes par pattern-matching sur 8 catégories cliniques (`grippe`, `gastro`, `respiratoire`, `stress_anxiété`, `allergie`, `hypertension`, `diabète`, `bénin`) et appelle le serveur MCP pour détecter les red flags.

**PhysicianReview** — Nœud de validation humaine. LangGraph suspend l'exécution **avant** ce nœud (`interrupt_before=["physician_review"]`, `MemorySaver` comme checkpointer). Le médecin reçoit la synthèse et peut approuver — le workflow reprend vers ReportAgent — ou rejeter — le diagnostic repart de zéro.

**ReportAgent** — Génère le rapport clinique final en intégrant : la synthèse du diagnostic, la note du médecin superviseur, les recommandations MCP (`get_medical_guidelines`, `generate_interim_care_plan`) et la mention légale obligatoire.

### Diagramme de séquence

```
Patient         Frontend       API FastAPI      LangGraph         Médecin
  │                │               │                │                │
  │ Saisit infos   │               │                │                │
  │────────────────►               │                │                │
  │                │ POST /start   │                │                │
  │                │──────────────►│                │                │
  │                │               │ Question 1     │                │
  │◄───────────────────────────────│                │                │
  │ Répond (×5)    │               │                │                │
  │────────────────►               │                │                │
  │                │               │ Analyse sympt. │                │
  │                │               │───────────────►│                │
  │                │  Synthèse     │                │ INTERRUPTION   │
  │                │◄──────────────│◄───────────────│                │
  │                │               │                │ Validation     │
  │                │               │◄───────────────────────────────►│
  │                │               │ POST /resume   │                │
  │                │               │───────────────►│                │
  │                │  Rapport      │                │                │
  │◄───────────────│◄──────────────│◄───────────────│                │
```

---

## Installation

### Prérequis

- Python **3.14** (spécifié dans `.python-version`)
- [**Ollama**](https://ollama.ai) installé localement
- [**uv**](https://docs.astral.sh/uv/) (recommandé) ou `pip`

### Étapes

```bash
# 1. Cloner le dépôt
git clone https://github.com/BouthainaBoubou/medical_multi_agent.git
cd medical_multi_agent

# 2. Installer les dépendances
uv sync
# ou avec pip :
pip install -e .

# 3. Télécharger le modèle LLM
ollama pull qwen2.5:7b

# 4. Créer le fichier d'environnement
echo "OPENAI_API_KEY=not-needed" > .env
```

> Le fichier `.env` est requis par LangChain même si vous utilisez Ollama. La valeur de la clé importe peu.

---

## Lancement

### Option 1 — Script tout-en-un (Windows)

```bash
launch.bat
```

Ce script démarre le backend FastAPI sur le port **8000** et le frontend Streamlit sur le port **8501** dans deux fenêtres séparées.

### Option 2 — Lancement manuel (2 terminaux)

**Terminal 1 — API FastAPI**
```bash
uv run uvicorn backend.app.api:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 — Frontend Streamlit**
```bash
uv run streamlit run frontend/app.py --server.port 8501
```

### Option 3 — LangGraph Studio

```bash
langgraph dev
# Puis ouvrir https://smith.langchain.com/studio
```

LangGraph Studio utilise la fonction `build_graph()` configurée dans `langgraph.json`.

### URLs de service

| Service | URL |
|---------|-----|
| Frontend Streamlit | http://localhost:8501 |
| API FastAPI | http://localhost:8000 |
| Documentation Swagger | http://localhost:8000/docs |

---

## API — Documentation des routes

### `GET /health`
Vérifie que l'API est opérationnelle.

**Réponse** `200`
```json
{ "status": "ok", "service": "Medical Multi-Agent API" }
```

---

### `POST /consultation/start`
Démarre une nouvelle session de consultation.

**Corps de la requête**
```json
{
  "patient_info": {
    "prenom": "Marie",
    "nom": "Dupont",
    "age": 34,
    "sexe": "Femme",
    "symptomes": "Fièvre à 38.8°C depuis 3 jours, maux de tête intenses",
    "antecedents": "Asthme léger, allergie à la pénicilline"
  }
}
```

**Réponse** `200`
```json
{
  "session_id": "uuid-xxxx",
  "question": "Depuis combien de temps avez-vous ces symptômes exactement ?"
}
```

---

### `POST /consultation/{session_id}/answer`
Enregistre la réponse du patient à la question courante.

**Corps de la requête**
```json
{ "answer": "La fièvre monte à 38.8°C le soir depuis 3 jours" }
```

**Comportement** — Si c'est la 5ème réponse, déclenche l'analyse complète (pattern-matching + red flags MCP) et passe en `physician_review`. Sinon, retourne la question suivante.

---

### `POST /consultation/{session_id}/resume`
Validation Human-in-the-Loop par le médecin superviseur.

**Corps de la requête**
```json
{
  "approved": true,
  "physician_note": "Syndrome grippal probable. Paracétamol 1g × 3/j, repos strict, hydratation 2L/j."
}
```

Si `approved: false`, le diagnostic repart de zéro (les réponses sont effacées).

---

### `GET /consultation/{session_id}/report`
Retourne le rapport clinique final structuré après validation médecin.

**Réponse** `200`
```json
{
  "session_id": "uuid-xxxx",
  "diagnostic": "Syndrome grippal probable",
  "confidence": 4,
  "synthesis": "Patient présentant fièvre, toux sèche et fatigue intense...",
  "red_flags": [],
  "interim_care": "Repos, paracétamol, hydratation...",
  "physician_note": "Syndrome grippal probable...",
  "urgency_level": 3
}
```

---

## Serveur MCP — Outils médicaux

Le serveur MCP (`mcp_server/server.py`) expose 5 outils via le protocole stdio JSON-RPC 2.0 (FastMCP). Si le serveur n'est pas disponible, le client (`tools/mcp_client.py`) bascule automatiquement vers des implémentations locales équivalentes.

| Outil MCP | Description |
|-----------|-------------|
| `check_red_flags` | Détecte les signaux d'alerte dans les symptômes (urgence cardiaque, neurologique, hémorragie, anaphylaxie, sepsis) |
| `get_medical_guidelines` | Retourne les recommandations cliniques générales pour un symptôme donné |
| `generate_interim_care_plan` | Génère un plan de soins intermédiaires à partir de la synthèse diagnostique |
| `assess_severity` | Évalue le niveau de sévérité des symptômes (1 à 5) |
| `get_emergency_contacts` | Retourne les contacts d'urgence adaptés à la situation |

---

## Interface Frontend

Le frontend Streamlit (`frontend/app.py`) implémente un thème **Night Clinic** (fond sombre bleu nuit, typographie Space Grotesk + JetBrains Mono) et couvre 4 écrans :

| Écran | Contenu |
|-------|---------|
| **Accueil** | Page d'accueil avec statut API en temps réel et présentation des 4 composants |
| **Formulaire patient** | Saisie prénom, nom, âge, sexe, symptômes et antécédents médicaux |
| **Consultation** | Chat interactif — 5 questions/réponses avec compteur et bulles stylées |
| **Validation médecin** | Synthèse diagnostique, red flags, plan de soins MCP, formulaire de validation/rejet |
| **Rapport final** | Rapport complet, indicateur d'urgence, barre de confiance IA, export TXT |

Le panneau latéral affiche en temps réel le statut des 4 agents IA, les outils MCP utilisés et les informations de session.

---

## Cas de test

**Cas 1 — Syndrome grippal** *(cas nominal)*
> Symptômes : "Fièvre à 38.8°C depuis 3 jours, maux de tête, courbatures"  
> Orientation attendue : `grippe` — niveau d'urgence 3 (consultation programmée)

**Cas 2 — Urgence cardiaque** *(red flags)*
> Symptômes : "Douleur thoracique intense et essoufflement soudain"  
> Orientation attendue : `urgence` — `urgence_cardiaque` détectée par MCP — niveau d'urgence 1

**Cas 3 — Cas bénin** *(surveillance)*
> Symptômes : "Légère fatigue et petit rhume depuis hier"  
> Orientation attendue : `bénin` — niveau d'urgence 3 (surveillance à domicile)

---

## Captures d'écran

| Écran | Fichier |
|-------|---------|
| Accueil | `screenshots/01_accueil.png` |
| Formulaire patient | `screenshots/02_formulaire.png` |
| Consultation — chat questions | `screenshots/03_consultation.png` |
| Validation médecin — synthèse | `screenshots/04_medecin_haut.png` |
| Validation médecin — note + boutons | `screenshots/04_medecin_bas.png` |
| Rapport final — haut | `screenshots/05_rapport_haut.png` |
| Rapport final — bas | `screenshots/05_rapport_bas.png` |
| Architecture | `screenshots/architecture.png` |

![Accueil](screenshots/01_accueil.png)
![Formulaire patient](screenshots/02_formulaire.png)
![Consultation](screenshots/03_consultation.png)
![Validation médecin haut](screenshots/04_medecin_haut.png)
![Validation médecin bas](screenshots/04_medecin_bas.png)
![Rapport final haut](screenshots/05_rapport_haut.png)
![Rapport final bas](screenshots/05_rapport_bas.png)

---

## Fonctionnalités implémentées

- [x] Architecture Supervisor + 3 agents métiers (DiagnosticAgent, PhysicianReview, ReportAgent)
- [x] Human-in-the-Loop réel via `interrupt_before=["physician_review"]` + `MemorySaver`
- [x] 5 questions progressives via le tool `ask_patient`
- [x] Détection des red flags via le serveur MCP (`check_red_flags`)
- [x] Plan de soins intermédiaires via MCP (`generate_interim_care_plan`)
- [x] Recommandations cliniques via MCP (`get_medical_guidelines`)
- [x] Serveur MCP avec 5 outils médicaux (FastMCP, stdio JSON-RPC)
- [x] API FastAPI avec routes documentées (Swagger sur `/docs`)
- [x] Frontend Streamlit 4 écrans (thème Night Clinic dark mode)
- [x] Panneau latéral temps réel — statut agents + MCP tools + session
- [x] Export rapport TXT téléchargeable
- [x] Compatible LangGraph Studio (`build_graph`)
- [x] Fallback local si le serveur MCP est indisponible
- [x] Mention légale obligatoire dans chaque rapport
- [x] Indicateur de santé API (`GET /health`) affiché dans l'interface

---

## Mention légale

Ce système a été développé dans un cadre **académique** uniquement. Les orientations cliniques produites sont préliminaires et non validées médicalement. Ce logiciel **ne remplace pas** une consultation avec un professionnel de santé qualifié.

En cas de symptômes graves ou d'urgence, appelez le **15 (SAMU)** ou le **112**.

---

*MEDIAI — LangGraph · FastAPI · MCP Server · Streamlit · Ollama*