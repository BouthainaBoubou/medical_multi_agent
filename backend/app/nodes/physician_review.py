"""
PhysicianReview — Nœud Human-in-the-Loop

LangGraph s'interrompt AVANT ce nœud grâce à interrupt_before=["physician_review"].
Quand le graphe reprend (après update_state), physician_validation est déjà rempli.
Ce nœud ne fait que logger et passer la main au supervisor.
"""


def physician_review_node(state: dict) -> dict:
    """
    Nœud de revue médicale.

    Comportement LangGraph :
      - Le graphe est interrompu AVANT d'entrer ici (interrupt_before)
      - Le frontend appelle /consultation/{id}/physician pour fournir
        physician_validation et physician_treatment
      - L'API reprend le graphe via graph.update_state() + graph.stream(None, ...)
      - Quand ce nœud s'exécute, la validation est déjà dans l'état
    """
    clinical_summary = state.get("clinical_summary", "Non disponible")
    recommendation   = state.get("intermediate_recommendation", "Non disponible")
    validation       = state.get("physician_validation")
    treatment        = state.get("physician_treatment")

    print("\n" + "=" * 60)
    print("  PHYSICIAN REVIEW — Human-in-the-Loop")
    print("=" * 60)
    print(f" Synthèse clinique :\n{clinical_summary}\n")
    print(f" Recommandation intermédiaire :\n{recommendation}\n")

    if validation:
        print(f" Validation médecin : {validation}")
        print(f" Traitement proposé : {treatment}")
    else:
        # Ne devrait pas arriver — l'interruption est censée bloquer avant ce nœud
        print(" En attente de validation médecin... (interruption LangGraph active)")

    print("=" * 60 + "\n")

    # Pas de modification de l'état — le supervisor va router vers report
    return state