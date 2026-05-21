from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate
from backend.app.llm import llm

# ============================================================
# QUESTIONS TEMPLATES — une par question (1 à 5)
# Chaque question couvre un axe clinique DISTINCT :
#   1. Durée / chronologie
#   2. Symptômes associés
#   3. Intensité / évolution
#   4. Facteurs aggravants / soulageants
#   5. Médicaments pris / automédication
# Les antécédents sont déjà collectés dans le formulaire patient,
# donc on ne les redemande PAS ici.
# ============================================================

QUESTIONS_TEMPLATES = [
    # Q1 — Chronologie
    "Depuis combien de temps exactement ressentez-vous ces symptômes, et ont-ils commencé brutalement ou progressivement ?",
    # Q2 — Symptômes associés
    "Avez-vous d'autres symptômes associés en ce moment (fièvre, nausées, vertiges, toux, fatigue, douleurs) ?",
    # Q3 — Intensité / évolution
    "Sur une échelle de 1 à 10, comment évaluez-vous l'intensité de vos symptômes, et ont-ils plutôt empiré, amélioré ou stagné depuis le début ?",
    # Q4 — Facteurs aggravants / soulageants
    "Y a-t-il des situations, positions ou activités qui aggravent ou au contraire soulagent vos symptômes ?",
    # Q5 — Automédication / traitements en cours
    "Avez-vous déjà pris quelque chose pour soulager ces symptômes (médicaments, repos, autres) ? Si oui, avec quel résultat ?",
]

# Questions de secours indexées par numéro, utilisées si le LLM échoue ou répète
FALLBACK_QUESTIONS = {
    1: "Depuis combien de temps avez-vous ces symptômes ?",
    2: "Ressentez-vous d'autres symptômes en dehors de ceux que vous avez mentionnés ?",
    3: "Comment évaluez-vous l'intensité de vos symptômes sur 10, et évoluent-ils ?",
    4: "Qu'est-ce qui aggrave ou soulage vos symptômes ?",
    5: "Avez-vous pris des médicaments ou des remèdes pour ces symptômes ?",
}


@tool
def ask_patient(description: str, answers_so_far: list, question_number: int) -> str:
    """
    Pose une question médicale personnalisée au patient.

    Args:
        description     : Description initiale du patient
        answers_so_far  : Réponses déjà reçues
        question_number : Numéro de la question à poser (1-5)

    Returns:
        Question personnalisée prête à afficher au patient
    """
    # Choisir le template de base pour cette question
    idx = min(question_number - 1, len(QUESTIONS_TEMPLATES) - 1)
    base_question = QUESTIONS_TEMPLATES[idx]

    # Construire la liste des questions déjà posées pour que le LLM ne répète pas
    questions_posees = "\n".join(
        [f"- Q{i+1} : {QUESTIONS_TEMPLATES[i]}" for i in range(idx)]
    ) if idx > 0 else "Aucune"

    # Personnaliser la question avec le LLM selon le contexte du patient
    prompt = ChatPromptTemplate.from_messages([
        ("system", """Tu es un assistant médical académique. Tu poses des questions claires et simples en français.
Tu ne diagnostiques pas, tu collectes des informations cliniques.
Pose UNE SEULE question à la fois, courte et précise.
Ne commence pas par 'Bonjour' ou des formules de politesse.
Ne répète JAMAIS une question déjà posée dans la liste ci-dessous.
Chaque question doit aborder un sujet DIFFÉRENT des précédentes."""),
        ("human", """Cas patient : {description}

Questions déjà posées (NE PAS RÉPÉTER) :
{questions_posees}

Réponses déjà reçues :
{answers}

Question à reformuler pour cette étape : {base_question}

Reformule cette question de façon naturelle et adaptée au cas de ce patient.
La question doit porter UNIQUEMENT sur : {sujet}
Réponds UNIQUEMENT avec la question, sans introduction ni explication.""")
    ])

    SUJETS = {
        1: "la durée et le mode de début des symptômes",
        2: "les symptômes associés non encore mentionnés",
        3: "l'intensité et l'évolution des symptômes",
        4: "les facteurs qui aggravent ou soulagent les symptômes",
        5: "les médicaments ou remèdes déjà pris pour ces symptômes",
    }

    try:
        chain = prompt | llm
        response = chain.invoke({
            "description": description,
            "questions_posees": questions_posees,
            "nb": len(answers_so_far),
            "answers": "\n".join([f"- {a}" for a in answers_so_far]) if answers_so_far else "Aucune",
            "base_question": base_question,
            "sujet": SUJETS.get(question_number, "l'état général du patient"),
        })

        question = response.content.strip()

        # Sécurité anti-doublon : si le LLM renvoie la même question que la précédente,
        # utiliser le fallback statique
        if answers_so_far and question_number > 1:
            prev_template = QUESTIONS_TEMPLATES[idx - 1].lower()[:40]
            if prev_template in question.lower():
                question = FALLBACK_QUESTIONS.get(question_number, base_question)

    except Exception as e:
        print(f" LLM indisponible pour Q{question_number}, fallback statique : {e}")
        question = FALLBACK_QUESTIONS.get(question_number, base_question)

    print(f" Question {question_number}/5 : {question}")
    return question


@tool
def collect_answer(current_answers: list, new_answer: str) -> list:
    """
    Ajoute une réponse du patient à la liste des réponses.

    Args:
        current_answers : Liste des réponses existantes
        new_answer      : Nouvelle réponse à ajouter

    Returns:
        Liste mise à jour
    """
    return current_answers + [new_answer]