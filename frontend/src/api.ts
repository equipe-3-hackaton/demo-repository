export type Profile = {
  level: string;
  feedback: string;
  line: number;
  new: number;
  font: number;
  length: number;
  quest: string;
  age?: number;
  interests?: string;
  tone?: string;
  personality?: string;
};
export type Story = {
  id: string;
  hero: string;
  universe: string;
  theme: string;
  current_chapter: number;
  profile: Profile;
  revision: number;
  parent_id: string | null;
  status: string;
  cost: number | null;
  latest?: string;
  started_at: string;
};
export type Drawing = {
  id: string;
  name: string;
  description: string;
  ref: string;
};
export type Line = { speaker: string; text: string };
export type Draft = {
  title: string;
  segments: Line[];
  choices: string[];
  summary: string;
};
export type Detail = Story & {
  facts: {
    id: string;
    statement: string;
    subject: string;
    source_chapter_id: string;
  }[];
  characters: { name: string; traits: string; ref: string }[];
  chapters: { number: number; id: string; draft: Draft }[];
  world_elements: Drawing[];
  vocab_seen: { word: string; times_seen: number }[];
  runs: {
    id: string;
    status: string;
    number: number;
    started_at: string;
    request: { choice: string };
  }[];
  threads: { description: string; due: number }[];
  relationships: { state: string }[];
};
export type Iteration = {
  id: string;
  number: number;
  draft: Draft;
  plan: { consequence: string };
  report: {
    safe: boolean;
    word_count: number;
    passed: boolean;
    total: number;
    scores: Record<string, number | null>;
    vocab: { new: string[] };
    safety_pass: boolean;
    issues: {
      quote?: string;
      fact_id?: string;
      source_chapter_id?: string;
      reason: string;
      correction: string;
    }[];
  };
  assets: { name: string; fixture: boolean; refs: string[] }[];
  pages: Line[][];
  elapsed_ms: number;
};
export type Run = {
  id: string;
  story_id: string;
  snapshot: Detail;
  status: string;
  stage: string;
  number: number;
  attempt: number;
  cost: number | null;
  duration: number;
  iterations: Iteration[];
  selected_id: string;
  base_revision: number;
  error?: string;
  request: {
    choice: string;
    feedback: string;
    models: Record<string, string>;
    providers: Record<string, string>;
  };
  calls: {
    attempt: number;
    stage: string;
    model: string;
    duration_ms: number;
    provider: string;
    billing_mode: string;
    usage: {
      total_tokens?: number;
      input_tokens?: number;
      output_tokens?: number;
    };
    estimated_eur: number | null;
    equivalent_eur: number | null;
    status: string;
  }[];
};
export type Health = {
  database: boolean;
  storage_mode: string;
  agy: boolean;
  quota?: { remaining: number; reset: string | null } | null;
  models: Record<string, string>;
  providers: Record<string, string>;
  gemini_key: boolean;
  image_requested: boolean;
  paid_fallback: boolean;
  errors: string[];
};
export async function api<T>(path: string, body?: object): Promise<T> {
  const res = await fetch(
    "/api/" + path,
    body
      ? body instanceof FormData
        ? { method: "POST", body }
        : {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
          }
      : {},
  );
  const result = await res.json();
  if (!res.ok) throw new Error(result.detail || "Connexion impossible");
  return result;
}
export const asset = (name: string) =>
  "/api/assets/" + encodeURIComponent(name);
