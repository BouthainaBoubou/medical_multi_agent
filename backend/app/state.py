from typing import Annotated, Optional
from typing_extensions import TypedDict, Literal
from langgraph.graph.message import add_messages


class MedicalState(TypedDict, total=False):
    # ── Messages LangGraph ──────────────────────────────────────────────────
    messages: Annotated[list, add_messages]

    # ── Données patient ─────────────────────────────────────────────────────
    patient_description: str          # Description initiale saisie par le patient
    patient_answers: list[str]        # Réponses aux 5 questions

    # ── Phase diagnostic ────────────────────────────────────────────────────
    question_count: int               # Nombre de questions posées (0-5)
    current_question: Optional[str]   # Dernière question posée au patient
    clinical_summary: str             # Synthèse clinique préliminaire
    intermediate_recommendation: str  # Recommandation intermédiaire prudente
    diagnosis_orientation: str        # Catégorie détectée (grippe, gastro, etc.)
    is_emergency: bool                # True si red flags détectés

    # ── Phase médecin (Human-in-the-Loop) ───────────────────────────────────
    physician_validation: Optional[str]   # Texte de validation du médecin
    physician_treatment: Optional[str]    # Traitement proposé par le médecin

    # ── Rapport final ───────────────────────────────────────────────────────
    final_report: Optional[str]           # Rapport structuré complet

    # ── Workflow / routage ──────────────────────────────────────────────────
    current_step: str                 # Étape en cours (start, diagnostic, physician_review, report, END)
    next_agent: str                   # Prochain nœud à activer
    next: Literal[                    # Champ de routage LangGraph
        "diagnostic_agent",
        "physician_review",
        "report_agent",
        "FINISH"
    ]