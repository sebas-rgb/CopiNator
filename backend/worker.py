"""Cloudflare entrypoint for the diagnosis API."""

import json
from urllib.parse import urlsplit

from js import JSON
from workers import Response, WorkerEntrypoint

from scoring import AGENTS_SQL, QUESTIONS_SQL, WEIGHTS_SQL, prepare_round, rank_agents

MAX_BODY_BYTES = 32_768


def reply(payload, status=200, headers=None):
    return Response.json(payload, status=status, headers={"Cache-Control": "no-store", **(headers or {})})


class Default(WorkerEntrypoint):
    async def rows(self, sql):
        result = await self.env.DB.prepare(sql).all()
        return json.loads(JSON.stringify(result.results))

    async def fetch(self, request):
        if urlsplit(request.url).path != "/api/diagnosis/round":
            return reply({"error": "Ruta desconocida."}, 404)
        if request.method != "POST":
            return reply({"error": "Método no permitido."}, 405, {"Allow": "POST"})
        if (request.headers.get("Content-Type") or "").partition(";")[0].strip().lower() != "application/json":
            return reply({"error": "Se requiere application/json."}, 415)

        try:
            size = int(request.headers.get("Content-Length") or "0")
        except ValueError:
            return reply({"error": "Tamaño de solicitud inválido."}, 400)
        if size > MAX_BODY_BYTES:
            return reply({"error": "Solicitud demasiado grande."}, 413)
        try:
            body = (await request.text()).encode("utf-8")
            if len(body) > MAX_BODY_BYTES:
                return reply({"error": "Solicitud demasiado grande."}, 413)
            payload = json.loads(body)
        except (ValueError, UnicodeError):
            return reply({"error": "JSON inválido."}, 400)
        if not isinstance(payload, dict) or not isinstance(payload.get("answers"), list):
            return reply({"error": "Se esperaba un objeto con una lista de respuestas."}, 400)

        answers = payload["answers"]
        try:
            questions = await self.rows(QUESTIONS_SQL)
            try:
                question, factors = prepare_round(answers, questions)
            except ValueError as error:
                return reply({"error": str(error)}, 400)
            if question is not None:
                return reply(question)
            agents = await self.rows(AGENTS_SQL)
            weights = await self.rows(WEIGHTS_SQL)
            return reply(rank_agents(agents, weights, factors))
        except Exception as error:
            print(f"Error al consultar el catálogo: {error}")
            return reply({"error": "No se pudo consultar el catálogo de diagnóstico."}, 500)
