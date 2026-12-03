"""Load the M365 recommendation catalog and weight matrix into SQLite."""

import argparse
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from openpyxl import load_workbook

BACKEND = Path(__file__).resolve().parent


def require_text(values, location):
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError(f"{location}: se esperaba texto en todas las columnas.")


def read_workbook(source):
    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        matrix = workbook["Matriz_Pesos"].iter_rows(min_row=4, values_only=True)
        catalog = workbook["Catalogo_Agentes"].iter_rows(min_row=4, values_only=True)
        header = next(matrix)
        catalog_header = next(catalog)
        if header[:3] != ("ID_Pregunta", "Bloque_Rutina", "Pregunta_Perfil_40_Anios"):
            raise ValueError("Encabezado inesperado en Matriz_Pesos.")
        if catalog_header[:2] != ("ID_Agente", "Nombre_Agente"):
            raise ValueError("Encabezado inesperado en Catalogo_Agentes.")
        labels = {}
        for label in header[3:]:
            if not isinstance(label, str) or not re.match(r"AG-\d+: ", label):
                break
            agent_id = label.split(":", 1)[0]
            if agent_id in labels:
                raise ValueError(f"Agente repetido en el encabezado: {agent_id}.")
            labels[agent_id] = label
        if not labels:
            raise ValueError("La matriz no contiene columnas de agentes.")
        positions = {agent_id: i for i, agent_id in enumerate(labels, 1)}

        agents = []
        for row_number, row in enumerate(catalog, 5):
            if all(value is None for value in row):
                continue
            agent_id, *fields = row[:5]
            require_text((agent_id, *fields), f"Catalogo_Agentes!{row_number}")
            if agent_id not in labels:
                raise ValueError(f"{agent_id} no tiene una columna en la matriz.")
            agents.append((agent_id, positions[agent_id], labels[agent_id], *fields))
        if len(agents) != len(labels) or {row[0] for row in agents} != set(labels):
            raise ValueError("El catálogo debe contener exactamente un registro por columna de agente.")

        questions, weights = [], []
        seen = set()
        for row_number, row in enumerate(matrix, 5):
            question_id, block, prompt = row[:3]
            if question_id == "TOTAL" or all(value is None for value in row):
                continue
            require_text((question_id, block, prompt), f"Matriz_Pesos!{row_number}")
            if not re.fullmatch(r"Q\d+", question_id) or question_id in seen:
                raise ValueError(f"Matriz_Pesos!{row_number}: ID de pregunta inválido o repetido.")
            seen.add(question_id)
            questions.append((question_id, len(questions) + 1, block, prompt))
            for agent_id, weight in zip(labels, row[3:3 + len(labels)], strict=True):
                if type(weight) not in (int, float) or not 0 <= weight <= 1:
                    raise ValueError(f"{question_id}/{agent_id}: se esperaba un peso numérico entre 0 y 1.")
                weights.append((question_id, agent_id, weight))
        if not questions:
            raise ValueError("La matriz no contiene preguntas.")
        return agents, questions, weights
    finally:
        workbook.close()


def import_database(source, database):
    agents, questions, weights = read_workbook(source)
    schema = (BACKEND / "schema.sql").read_text(encoding="utf-8")
    with closing(sqlite3.connect(database)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        with conn:
            conn.executescript("BEGIN IMMEDIATE;\n" + schema)
            conn.execute("DELETE FROM question_agent_weights")
            conn.execute("DELETE FROM questions")
            conn.execute("DELETE FROM agents")
            conn.executemany(
                """INSERT INTO agents (id, position, matrix_label, name, description, usage_m365, license)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""", agents,
            )
            conn.executemany(
                "INSERT INTO questions (id, position, routine_block, prompt) VALUES (?, ?, ?, ?)", questions,
            )
            conn.executemany(
                "INSERT INTO question_agent_weights (question_id, agent_id, weight) VALUES (?, ?, ?)", weights,
            )
    return len(questions), len(agents), len(weights)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xlsx", type=Path, help="Ruta al Excel de origen")
    parser.add_argument("--db", type=Path, default=BACKEND / "catalog.sqlite3")
    args = parser.parse_args()
    if args.xlsx.resolve() == args.db.resolve():
        parser.error("El Excel de origen y la base de destino deben ser archivos distintos.")
    try:
        questions, agents, weights = import_database(args.xlsx, args.db)
    except (KeyError, OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"No se pudo importar: {error}\n")
    print(f"{args.db}: {questions} preguntas, {agents} agentes, {weights} pesos.")


if __name__ == "__main__":
    main()
