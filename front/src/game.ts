export type Choice = {
  value: string;
  label: string;
  factor: number;
};

export type Answer = { questionId: string; value: string };

export type Recommendation = {
  id: string;
  name: string;
  description: string;
  usage_m365: string;
  license: string;
  score: number;
  affinity: number;
  rank: number;
  priority: string;
};

export type QuestionLayout = { prompts: string[]; blocks: string[] };

export type Round =
  | { kind: "question"; questionId: string; current: number; total: number; block: string; text: string; choices: Choice[]; layout?: QuestionLayout }
  | { kind: "results"; agents: Recommendation[] };

export async function getRound(answers: readonly Answer[]): Promise<Round> {
  const response = await fetch("/api/diagnosis/round", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ answers }),
    signal: AbortSignal.timeout(12_000),
  });
  if (!response.ok) throw new Error(`Respuesta del servidor: ${response.status}`);
  return await response.json();
}
