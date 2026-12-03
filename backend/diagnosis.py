"""Read the local SQLite catalog for the diagnosis API."""

import sqlite3
from contextlib import closing
from pathlib import Path

from scoring import AGENTS_SQL, QUESTIONS_SQL, WEIGHTS_SQL, prepare_round, rank_agents

DATABASE = Path(__file__).with_name("catalog.sqlite3")


def get_round(answers, database=DATABASE):
    if not isinstance(answers, list):
        raise ValueError("answers debe ser una lista.")

    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("BEGIN")
        questions = conn.execute(QUESTIONS_SQL).fetchall()
        question, factors = prepare_round(answers, questions)
        if question is not None:
            return question
        agents = conn.execute(AGENTS_SQL).fetchall()
        weights = conn.execute(WEIGHTS_SQL)
        return rank_agents(agents, weights, factors)
