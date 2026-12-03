CREATE TABLE IF NOT EXISTS agents (
    id TEXT PRIMARY KEY NOT NULL,
    position INTEGER NOT NULL UNIQUE CHECK (position > 0),
    matrix_label TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    usage_m365 TEXT NOT NULL,
    license TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS questions (
    id TEXT PRIMARY KEY NOT NULL,
    position INTEGER NOT NULL UNIQUE CHECK (position > 0),
    routine_block TEXT NOT NULL,
    prompt TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS question_agent_weights (
    question_id TEXT NOT NULL REFERENCES questions(id),
    agent_id TEXT NOT NULL REFERENCES agents(id),
    weight REAL NOT NULL CHECK (weight BETWEEN 0 AND 1),
    PRIMARY KEY (question_id, agent_id)
) WITHOUT ROWID;

CREATE INDEX IF NOT EXISTS weights_by_agent
    ON question_agent_weights(agent_id);

CREATE VIEW IF NOT EXISTS question_metrics AS
WITH ranked AS (
    SELECT w.question_id, w.agent_id, a.matrix_label, w.weight,
           ROW_NUMBER() OVER (
               PARTITION BY w.question_id ORDER BY w.weight DESC, a.position
           ) AS rank,
           LEAD(w.weight) OVER (
               PARTITION BY w.question_id ORDER BY w.weight DESC, a.position
           ) AS next_weight
    FROM question_agent_weights AS w
    JOIN agents AS a ON a.id = w.agent_id
)
SELECT question_id, agent_id AS primary_agent_id, matrix_label AS primary_agent_label,
       weight - next_weight AS discrimination
FROM ranked
WHERE rank = 1;

CREATE VIEW IF NOT EXISTS agent_coverage AS
SELECT a.id AS agent_id,
       COUNT(CASE WHEN w.weight >= 0.80 THEN 1 END) AS primary_questions,
       COUNT(CASE WHEN w.weight >= 0.15 AND w.weight < 0.80 THEN 1 END) AS secondary_questions,
       SUM(w.weight) AS total_weight
FROM agents AS a
LEFT JOIN question_agent_weights AS w ON w.agent_id = a.id
GROUP BY a.id;
