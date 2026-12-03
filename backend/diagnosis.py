"""Read the SQLite catalog and reproduce the workbook's ranking."""

import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path

DATABASE = Path(__file__).with_name("catalog.sqlite3")
OPTIONS = (
    {"value": "daily", "label": "Totalmente mi día a día", "factor": 2},
    {"value": "often", "label": "Pasa bastante seguido", "factor": 1},
    {"value": "depends", "label": "Depende de la semana", "factor": 0},
    {"value": "rarely", "label": "Rara vez me toca", "factor": -1},
    {"value": "never", "label": "Para nada, no es lo mío", "factor": -2},
    {"value": "skip", "label": "Sin responder", "factor": 0},
)
FACTORS = {option["value"]: option["factor"] for option in OPTIONS}


def get_round(answers, database=DATABASE):
    if not isinstance(answers, list):
        raise ValueError("answers debe ser una lista.")

    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("BEGIN")
        questions = conn.execute(
            "SELECT id, routine_block, prompt FROM questions ORDER BY position"
        ).fetchall()
        if not questions:
            raise RuntimeError("El catálogo no contiene preguntas.")
        if len(answers) > len(questions):
            raise ValueError("Hay más respuestas que preguntas.")

        factors = {}
        for question, answer in zip(questions, answers):
            if not isinstance(answer, dict) or answer.get("questionId") != question["id"]:
                raise ValueError("Las respuestas deben seguir el orden de las preguntas del catálogo.")
            value = answer.get("value")
            if not isinstance(value, str) or value not in FACTORS:
                raise ValueError(f"Opción inválida para {question['id']}.")
            factors[question["id"]] = FACTORS[value]

        if len(answers) < len(questions):
            question = questions[len(answers)]
            return {
                "kind": "question",
                "questionId": question["id"],
                "current": len(answers) + 1,
                "total": len(questions),
                "block": question["routine_block"],
                "text": question["prompt"],
                "choices": OPTIONS,
                **({
                    "layout": {
                        "prompts": [row["prompt"] for row in questions],
                        "blocks": list(dict.fromkeys(row["routine_block"] for row in questions)),
                    },
                } if not answers else {}),
            }

        agents = conn.execute(
            "SELECT id, name, description, usage_m365, license FROM agents ORDER BY position"
        ).fetchall()
        scores = {agent["id"]: Decimal(0) for agent in agents}
        for row in conn.execute("SELECT question_id, agent_id, weight FROM question_agent_weights"):
            scores[row["agent_id"]] += Decimal(str(row["weight"])) * factors[row["question_id"]]

    ranked = sorted(agents, key=lambda agent: scores[agent["id"]], reverse=True)
    maximum = max(scores.values(), default=Decimal(0))
    results = []
    previous = None
    for position, agent in enumerate(ranked, 1):
        score = scores[agent["id"]]
        if previous is None or score != previous:
            rank = position
        previous = score
        if score <= 0:
            priority = "No aplica"
        elif rank == 1:
            priority = "Principal"
        elif rank <= 3:
            priority = "Complementario"
        else:
            priority = "Secundario"
        results.append({
            **dict(agent),
            "score": float(score),
            "affinity": float(score / maximum * 100) if score > 0 else 0,
            "rank": rank,
            "priority": priority,
        })
    return {"kind": "results", "agents": results}
