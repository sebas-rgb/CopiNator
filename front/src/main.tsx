import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { getRound, type Answer, type Recommendation, type Round, type QuestionLayout } from "./game";
import { catalogLayout } from "./catalog-layout";
import "./style.css";

const oraclePoses = ["daily", "often", "depends", "rarely", "never"] as const;
type OraclePose = (typeof oraclePoses)[number];

function isOraclePose(value: string): value is OraclePose {
  return oraclePoses.some(pose => pose === value);
}

function getOraclePose(answers: readonly Answer[]): OraclePose {
  const counts = new Map<OraclePose, number>();
  for (const { value } of answers) {
    if (isOraclePose(value)) counts.set(value, (counts.get(value) ?? 0) + 1);
  }

  // With a tie, prefer the most recent answer among the tied poses.
  const highestCount = Math.max(0, ...counts.values());
  for (const { value } of answers.slice().reverse()) {
    if (isOraclePose(value) && counts.get(value) === highestCount) return value;
  }
  return "depends";
}

const formatNumber = new Intl.NumberFormat("es", { maximumFractionDigits: 2 });

function Results({ agents }: { agents: Recommendation[] }) {
  const recommended = agents.filter(agent => agent.score > 0);
  if (recommended.length === 0) {
    return <p>No hubo puntajes positivos. Puedes corregir la última respuesta o iniciar un nuevo diagnóstico.</p>;
  }

  return (
    <>
      <p className="result-note">La afinidad es relativa al agente con mayor puntaje, que sirve de referencia del 100 %.</p>
      <ol className="results" aria-label="Agentes recomendados">
        {recommended.map(agent => (
          <li key={agent.id} value={agent.rank} className="result">
            <p className="eyebrow">{agent.priority}</p>
            <h2>{agent.name}</h2>
            <p className="result-score">{formatNumber.format(agent.affinity)} % de afinidad · {formatNumber.format(agent.score)} puntos</p>
            <p>{agent.description}</p>
            <p><strong>Cómo usarlo</strong> · {agent.usage_m365}</p>
            <p><strong>Licencia indicada en el catálogo</strong> · {agent.license}</p>
          </li>
        ))}
      </ol>
    </>
  );
}

function Game() {
  const [round, setRound] = useState<Round>();
  const [layout, setLayout] = useState<QuestionLayout>(catalogLayout);
  const [answers, setAnswers] = useState<Answer[]>([]);
  const [error, setError] = useState(false);
  const [busy, setBusy] = useState(true);
  const pending = useRef(false);
  const heading = useRef<HTMLHeadingElement>(null);
  const moveFocus = useRef(false);

  useLayoutEffect(() => {
    if (moveFocus.current) {
      heading.current?.focus();
      moveFocus.current = false;
    }
  }, [round]);

  async function load(nextAnswers: Answer[], focus = true) {
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    setError(false);
    try {
      const nextRound = await getRound(nextAnswers);
      moveFocus.current = focus;
      if (nextRound.kind === "question" && nextRound.layout) setLayout(nextRound.layout);
      setRound(nextRound);
      setAnswers(nextAnswers);
    } catch {
      setError(true);
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }

  useEffect(() => {
    void load([], false);
  }, []);

  const question = round?.kind === "question" ? round : undefined;
  const results = round?.kind === "results" ? round : undefined;
  const progress = question ? (question.current - 1) / question.total : results ? 1 : 0;
  const title = question?.text ?? (results
    ? "Agentes recomendados"
    : error ? "No se pudo iniciar el diagnóstico" : "Cargando preguntas…");

  function answer(value: string) {
    if (question) void load([...answers, { questionId: question.questionId, value }]);
  }

  return (
    <div className="shell">
      <header className="topbar">
        <div className="brand"><span aria-hidden="true">✧</span> Oráculo del Bosque</div>
        <button className="quiet restart" disabled={busy || answers.length === 0} onClick={() => void load([])}>
          <span aria-hidden="true">↻</span> Reiniciar
        </button>
      </header>

      <main className={results ? "board board-results" : "board"} aria-label="Diagnóstico de agentes Microsoft 365">
        <figure className="oracle">
          <div className="oracle-art" data-pose={getOraclePose(answers)} aria-hidden="true" />
          <figcaption>
            <span className="eyebrow"><span aria-hidden="true">✦</span> Microsoft 365</span>
            <p>Encuentra los agentes que mejor se adaptan a tu rutina.</p>
          </figcaption>
        </figure>

        <section className="panel" aria-busy={busy}>
          <div className={question ? "status status-question" : "status"}>
            <div className="status-label eyebrow">
              <span>{question?.block ?? (results ? "Resultado" : "Diagnóstico")}</span>
              {question && layout.blocks.map(block => <span key={block} className="layout-sample" aria-hidden="true">{block}</span>)}
            </div>
            {question && <span className="counter">Pregunta <strong>{question.current}</strong> de {question.total}</span>}
          </div>
          <div className="track" aria-hidden="true">
            <div style={{ width: `${progress * 100}%` }} />
          </div>

          <div className="prompt" aria-live="polite">
            <span className="spark" aria-hidden="true">✧</span>
            <div className="prompt-text">
              <h1 ref={heading} tabIndex={-1}>{title}</h1>
              {question && layout.prompts.map((prompt, index) => (
                <span key={index} className="layout-sample" aria-hidden="true">{prompt}</span>
              ))}
            </div>
          </div>

          {error && <p role="alert" className="error">Comprueba que el backend esté activo e inténtalo de nuevo.</p>}
          {!round && error && <button className="choice primary" onClick={() => void load([])}>Reintentar</button>}

          {question && (
            <>
              <div className="choices" role="group" aria-label="Opciones de respuesta">
                {question.choices.filter(choice => choice.value !== "skip").map(choice => (
                  <button key={choice.value} className="choice" disabled={busy} onClick={() => answer(choice.value)}>
                    {choice.label}
                  </button>
                ))}
              </div>
              {question.choices.some(choice => choice.value === "skip") &&
                <button className="quiet skip" disabled={busy} onClick={() => answer("skip")}>Saltar pregunta</button>}
            </>
          )}
          {results && (
            <>
              <Results agents={results.agents} />
              <button className="choice primary" disabled={busy} onClick={() => void load([])}>Iniciar otro diagnóstico</button>
            </>
          )}
          {round && (
            <button className="quiet undo" disabled={busy || answers.length === 0} onClick={() => void load(answers.slice(0, -1))}>
              <span aria-hidden="true">↶</span> Corregir respuesta anterior
            </button>
          )}
        </section>
      </main>
      <footer className="footer">Diagnóstico para líderes y gerentes · Microsoft 365 con licencia básica</footer>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(<Game />);
