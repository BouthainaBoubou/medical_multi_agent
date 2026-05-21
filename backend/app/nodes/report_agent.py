"""
ReportAgent — Génère le rapport final structuré et complet.
Utilise le client MCP pour le plan de soins.
"""
from backend.app.tools.mcp_client import generate_care_plan_sync
from datetime import datetime


def report_node(state: dict) -> dict:
    """
    Génère le rapport d'orientation clinique final.
    Sections : orientation, synthèse, recommandation, validation médecin,
    plan de soins (MCP), mention légale obligatoire.
    """
    print("\n REPORT AGENT — Génération du rapport final...")

    # Récupérer toutes les données de l'état
    summary        = state.get("clinical_summary", "Non disponible")
    recommendation = state.get("intermediate_recommendation", "Non disponible")
    validation     = state.get("physician_validation", "Non renseigné")
    treatment      = state.get("physician_treatment", "Non spécifié")
    orientation    = state.get("diagnosis_orientation", "non_spécifique")
    is_emergency   = state.get("is_emergency", False)
    thread_id      = state.get("thread_id", "N/A")
    answers        = state.get("patient_answers", [])
    description    = state.get("patient_description", "Non renseigné")

    # Générer le plan de soins via MCP
    care_plan = generate_care_plan_sync(summary, recommendation, treatment)

    # Bandeau urgence si nécessaire
    urgency_banner = ""
    if is_emergency:
        urgency_banner = """
╔══════════════════════════════════════════════════════════════════╗
║       URGENCE MÉDICALE — CONSULTATION IMMÉDIATE REQUISE          ║
║      Appelez le 15 (SAMU) ou rendez-vous aux urgences            ║
╚══════════════════════════════════════════════════════════════════╝
"""

    # Résumé des questions-réponses patient
    qa_section = ""
    if answers:
        lines = []
        for i, ans in enumerate(answers, 1):
            lines.append(f"  Q{i} : {ans}")
        qa_section = "\n".join(lines)
    else:
        qa_section = "  Aucune réponse enregistrée"

    # Construction du rapport structuré
    report = f"""{urgency_banner}
RAPPORT D'ORIENTATION CLINIQUE PRÉLIMINAIRE
═══════════════════════════════════════════════════════════════════
Date             : {datetime.now().strftime('%d/%m/%Y à %H:%M')}
ID Consultation  : {thread_id}
═══════════════════════════════════════════════════════════════════

1. CAS PATIENT INITIAL
───────────────────────────────────────────────────────────────────
{description}

2. RÉPONSES AUX 5 QUESTIONS DIAGNOSTIQUES
───────────────────────────────────────────────────────────────────
{qa_section}

3. ORIENTATION DIAGNOSTIQUE PRÉLIMINAIRE
───────────────────────────────────────────────────────────────────
Catégorie  : {orientation.upper().replace('_', ' ')}
Niveau     : {'URGENCE' if is_emergency else ' Standard'}

4. SYNTHÈSE CLINIQUE PRÉLIMINAIRE
───────────────────────────────────────────────────────────────────
{summary}

5. RECOMMANDATION INTERMÉDIAIRE
───────────────────────────────────────────────────────────────────
{recommendation}

6. VALIDATION MÉDECIN TRAITANT (Human-in-the-Loop)
───────────────────────────────────────────────────────────────────
Validation      : {validation}
Traitement      : {treatment}

7. PLAN DE SOINS PERSONNALISÉ (via MCP)
───────────────────────────────────────────────────────────────────
{care_plan}

═══════════════════════════════════════════════════════════════════
  MENTION LÉGALE OBLIGATOIRE
═══════════════════════════════════════════════════════════════════

Ce rapport a été généré par un système multi-agents académique
développé dans le cadre d'un projet de fin d'études.

► Ce système ne remplace PAS une consultation médicale.
► Ce rapport ne constitue PAS un diagnostic médical définitif.
► En cas de doute ou d'aggravation, consultez immédiatement
  un médecin ou appelez le 15 (SAMU).

═══════════════════════════════════════════════════════════════════
"""

    state["final_report"] = report
    state["current_step"] = "report"
    state["next_agent"]   = "supervisor"

    print(" Rapport généré avec succès")
    return state