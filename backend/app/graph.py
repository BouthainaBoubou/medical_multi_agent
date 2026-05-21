"""
graph.py — Graphe LangGraph principal du système médical multi-agents

Workflow :
  START → Supervisor → DiagnosticAgent (×5 questions) → Supervisor
        → [INTERRUPTION] PhysicianReview → Supervisor
        → ReportAgent → Supervisor → END
"""
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from backend.app.state import MedicalState
from backend.app.nodes.supervisor import supervisor_node
from backend.app.nodes.diagnostic_agent import diagnostic_node
from backend.app.nodes.physician_review import physician_review_node
from backend.app.nodes.report_agent import report_node


def create_medical_graph(checkpointer=None):
    """
    Construit et compile le graphe médical.

    Args:
        checkpointer : instance de MemorySaver ou SqliteSaver (pour persister l'état)
                       Obligatoire pour que interrupt_before fonctionne.

    Returns:
        Graphe LangGraph compilé avec Human-in-the-Loop sur physician_review
    """
    workflow = StateGraph(MedicalState)

    # ── Nœuds ────────────────────────────────────────────────────────────
    workflow.add_node("supervisor",       supervisor_node)
    workflow.add_node("diagnostic",       diagnostic_node)
    workflow.add_node("physician_review", physician_review_node)
    workflow.add_node("report",           report_node)

    # ── Edges conditionnels depuis supervisor ─────────────────────────────
    workflow.add_conditional_edges(
        "supervisor",
        lambda state: state.get("next_agent", "END"),
        {
            "diagnostic":       "diagnostic",
            "physician_review": "physician_review",
            "report":           "report",
            "END":              END,
        }
    )

    # ── Retour systématique vers supervisor après chaque agent ────────────
    workflow.add_edge("diagnostic",       "supervisor")
    workflow.add_edge("physician_review", "supervisor")
    workflow.add_edge("report",           "supervisor")

    # ── Point d'entrée ────────────────────────────────────────────────────
    workflow.set_entry_point("supervisor")

    # ── Compilation avec Human-in-the-Loop ────────────────────────────────
    # interrupt_before=["physician_review"] :
    #   LangGraph suspend le graphe AVANT d'entrer dans physician_review_node.
    #   Le médecin fournit sa validation via update_state(), puis stream(None)
    #   reprend l'exécution depuis ce point.
    if checkpointer:
        return workflow.compile(
            checkpointer=checkpointer,
            interrupt_before=["physician_review"]
        )
    else:
        # Sans checkpointer : pour tests unitaires sans interruption
        return workflow.compile()


def build_graph():
    """
    Point d'entrée requis par langgraph.json pour LangGraph Studio.
    Crée un MemorySaver et retourne le graphe compilé.
    """
    checkpointer = MemorySaver()
    return create_medical_graph(checkpointer=checkpointer)


# ============================================================
# TEST LOCAL — python -m backend.app.graph
# ============================================================

if __name__ == "__main__":
    checkpointer = MemorySaver()
    graph = create_medical_graph(checkpointer=checkpointer)
    config = {"configurable": {"thread_id": "test-local-001"}}

    initial_state = {
        "patient_description": "J'ai mal à la tête et de la fièvre depuis 3 jours",
        "patient_answers":     [],
        "clinical_summary":    "",
        "intermediate_recommendation": "",
        "physician_validation": None,
        "physician_treatment":  None,
        "final_report":         None,
        "current_step":         "start",
        "question_count":       0,
        "next_agent":           "",
    }

    print(" DÉMARRAGE — Phase diagnostic\n")

    # Phase 1 : diagnostic (le graphe s'arrête avant physician_review)
    for event in graph.stream(initial_state, config=config):
        node_name = list(event.keys())[0]
        print(f"  ↳ Nœud exécuté : {node_name}")

    print("\n INTERRUPTION LangGraph — Médecin requis")

    # Injection de la validation médecin (simule le Human-in-the-Loop)
    graph.update_state(config, {
        "physician_validation": "Syndrome grippal probable, pas d'urgence",
        "physician_treatment":  "Paracétamol 1g × 3/j, repos, hydratation abondante"
    })

    print(" Validation médecin injectée — Reprise du graphe\n")

    # Phase 2 : reprise après validation
    for event in graph.stream(None, config=config):
        node_name = list(event.keys())[0]
        print(f"  ↳ Nœud exécuté : {node_name}")

    # Afficher le rapport final
    final = graph.get_state(config)
    report = final.values.get("final_report", "")
    if report:
        print("\n" + "=" * 60)
        print(" RAPPORT FINAL (extrait)")
        print("=" * 60)
        print(report[:600] + "...")
    else:
        print("  Rapport non généré")