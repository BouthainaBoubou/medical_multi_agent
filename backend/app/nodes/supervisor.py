# ============================================================
# SUPERVISOR — Orchestre tout le workflow médical
# START → Diagnostic (boucle 5Q) → PhysicianReview → Report → END
# ============================================================

def supervisor_node(state: dict) -> dict:
    """
    Le Supervisor décide du prochain agent à activer selon l'état courant.
    C'est lui qui contrôle le flux du graphe LangGraph.
    """
    current_step    = state.get("current_step", "start")
    question_count  = state.get("question_count", 0)
    clinical_summary = state.get("clinical_summary", "")
    physician_validation = state.get("physician_validation", None)
    final_report    = state.get("final_report", None)

    # ── 1. DÉMARRAGE → envoyer au Diagnostic ───────────────────────────────
    if current_step == "start":
        print(" SUPERVISOR : Démarrage → DiagnosticAgent")
        return {
            "next_agent": "diagnostic",
            "current_step": "diagnostic"
        }

    # ── 2. DIAGNOSTIC : boucle jusqu'à 5 questions + synthèse ──────────────
    if current_step == "diagnostic":
        if question_count >= 5 and clinical_summary:
            print(" SUPERVISOR : Diagnostic terminé → PhysicianReview")
            return {
                "next_agent": "physician_review",
                "current_step": "physician_review"
            }
        else:
            print(f" SUPERVISOR : Diagnostic continue ({question_count}/5)")
            return {
                "next_agent": "diagnostic",
                "current_step": "diagnostic"
            }

    # ── 3. PHYSICIAN REVIEW : attend la validation du médecin ──────────────
    # NOTE : LangGraph s'interrompt AVANT ce nœud (interrupt_before)
    # Quand il arrive ici, le médecin a déjà fourni physician_validation
    if current_step == "physician_review":
        if physician_validation is not None:
            print(" SUPERVISOR : Médecin validé → ReportAgent")
            return {
                "next_agent": "report",
                "current_step": "report"
            }
        else:
            # Ne devrait pas arriver (l'interruption est avant le nœud)
            print(" SUPERVISOR : Attente médecin (Human-in-the-Loop actif)")
            return {
                "next_agent": "physician_review",
                "current_step": "physician_review"
            }

    # ── 4. REPORT : génère le rapport puis termine ──────────────────────────
    if current_step == "report":
        if final_report is not None:
            print(" SUPERVISOR : Rapport généré → END")
            return {
                "next_agent": "END",
                "current_step": "END"
            }
        else:
            print(" SUPERVISOR : Génération du rapport...")
            return {
                "next_agent": "report",
                "current_step": "report"
            }

    # ── 5. FIN ──────────────────────────────────────────────────────────────
    if current_step == "END":
        return {
            "next_agent": "END",
            "current_step": "END"
        }

    # Sécurité : état inconnu → arrêt propre
    print(f" SUPERVISOR : État inconnu ({current_step}), arrêt sécurisé")
    return {
        "next_agent": "END",
        "current_step": "END"
    }