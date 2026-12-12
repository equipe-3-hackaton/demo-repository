import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Feather,
  BookOpen,
  History,
  Settings,
  Plus,
  ArrowUpRight,
  Search,
  ArrowLeft,
  ChevronRight,
  Clock3,
  Layers,
  GitFork,
  Sparkles,
  Printer,
  Check,
  X,
  ImagePlus,
  LibraryBig,
  Activity,
  NotebookText,
  ShieldCheck,
  ArrowRight,
  Mail,
  LoaderCircle,
} from "lucide-react";
import {
  api,
  asset,
  type Detail,
  type Story,
  type Drawing,
  type Run,
  type Health,
  type Iteration,
} from "./api";
import { active, euro, label, group } from "./format.mjs";
import "@fontsource-variable/dm-sans";
import "@fontsource-variable/fraunces";
import "./style.css";

const go = (path = "") => {
  location.hash = "/" + path;
  window.scrollTo(0, 0);
};
const date = (s: string) =>
  new Date(s).toLocaleString("fr-FR", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
const chapters = (s: Story) => "Chapitre " + s.current_chapter + " / 12";
const modes: Record<string, string> = {
  text: "Texte",
  image: "Illustration",
  vision: "Vision",
};
const titles: Record<string, string> = {
  text_review: "Critique littéraire",
  architect: "Scénariste",
  writer: "Rédacteur",
  illustrator: "Illustrateur",
  reviewer: "Critique",
  archivist: "Archiviste",
  engagement: "Engagement",
  canon: "Canon",
  visual: "Visuel",
  reading: "Lecture",
  choice: "Choix",
};
const themes: Record<string, string> = {
  castle: "Le Royaume des Brumes",
  forest: "La Forêt des Murmures",
  sea: "Le Secret des Océans",
  space: "Les Gardiens des Étoiles",
};
const feedback: Record<string, string> = {
  hard: "Trop difficile",
  perfect: "Parfait",
  easy: "Trop facile",
};
function useLoad<T>(path: string, repeat?: (v: T) => boolean) {
  const [v, set] = useState<T>(),
    [err, error] = useState(""),
    [tick, retry] = useState(0);
  useEffect(() => {
    let dead = false,
      timer: number;
    async function load() {
      try {
        const data = await api<T>(path);
        if (dead) return;
        set(data);
        error("");
        if (repeat?.(data)) timer = window.setTimeout(load, 1300);
      } catch (e) {
        if (!dead) error((e as Error).message);
      }
    }
    load();
    return () => {
      dead = true;
      clearTimeout(timer);
    };
  }, [path, tick]);
  return { v, err, refresh: () => retry((x) => x + 1) };
}
function useAction() {
  const [busy, set] = useState(false),
    [error, fail] = useState("");
  async function act(fn: () => Promise<void>) {
    if (busy) return;
    set(true);
    fail("");
    try {
      await fn();
    } catch (e) {
      fail((e as Error).message);
    } finally {
      set(false);
    }
  }
  return { act, busy, error };
}
function Loading({ load }: { load: { err: string; refresh: () => void } }) {
  return load.err ? (
    <div className="alert">
      {load.err} <button onClick={load.refresh}>Réessayer</button>
    </div>
  ) : (
    <p>
      <LoaderCircle className="spin" /> Chargement…
    </p>
  );
}
function Badge({ status }: { status: string }) {
  return <span className={"badge " + group(status)}>{label(status)}</span>;
}
function Back({
  path = "",
  children = "Bibliothèque",
}: {
  path?: string;
  children?: React.ReactNode;
}) {
  return (
    <button className="plain back" onClick={() => go(path)}>
      <ArrowLeft />
      {children}
    </button>
  );
}
function Header({ page, health }: { page: string; health?: Health }) {
  const demo = Object.values(health?.providers ?? {}).filter(
    (x) => x === "demo",
  ).length;
  return (
    <header>
      <div className="wrap bar">
        <button className="brand plain" onClick={() => go()}>
          <span>
            <Feather />
          </span>
          Plume
        </button>
        <nav>
          <button
            className={!["history", "settings"].includes(page) ? "on" : ""}
            onClick={() => go()}
          >
            <LibraryBig />
            Bibliothèque
          </button>
          <button
            className={page === "history" ? "on" : ""}
            onClick={() => go("history")}
          >
            <History />
            Générations
          </button>
        </nav>
        <div className="grow" />
        <button className="mode" onClick={() => go("settings")}>
          <i />
          {!health
            ? "Connexion…"
            : demo === 3
              ? "Mode démo"
              : demo
                ? "Mode mixte"
                : "Mode réel"}
        </button>
        <button
          title="Configuration"
          className="plain icon"
          onClick={() => go("settings")}
        >
          <Settings />
        </button>
      </div>
    </header>
  );
}
function Create({ close }: { close: () => void }) {
  const { busy, act, error } = useAction();
  return (
    <div className="shade">
      <form
        className="panel modal"
        onSubmit={(e) => {
          e.preventDefault();
          const data = Object.fromEntries(new FormData(e.currentTarget));
          act(async () => {
            const s = await api<Story>("stories", data);
            go("story/" + s.id);
          });
        }}
      >
        <div className="row">
          <h2>Nouvelle histoire</h2>
          <button className="plain" type="button" onClick={close}>
            <X />
          </button>
        </div>
        <p>
          Utilisez uniquement des personnages fictifs. L’histoire débute avec
          une première lettre déjà écrite.
        </p>
        <label>
          Prénom du héros
          <input name="hero" required maxLength={32} placeholder="Camille" />
        </label>
        <label>
          Univers
          <select name="theme">
            {Object.entries(themes).map(([v, t]) => (
              <option key={v} value={v}>
                {t}
              </option>
            ))}
          </select>
        </label>
        <label>
          Niveau de lecture
          <select name="level">
            {["CP", "CE1", "CE2", "CM1", "CM2", "6e"].map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </label>
        {error && <p className="alert">{error}</p>}
        <button disabled={busy} className="primary">
          Créer l’histoire <ArrowRight />
        </button>
      </form>
    </div>
  );
}
function Library({ history = false }: { history?: boolean }) {
  const load = useLoad<Story[]>("stories", (s) =>
    s.some((i) => active(i.status)),
  );
  const [filter, select] = useState("all"),
    [search, find] = useState(""),
    [newStory, create] = useState(false);
  if (!load.v || load.err) return <Loading load={load} />;
  const all = load.v,
    originals = all.filter((s) => !s.parent_id),
    branches = all.filter((s) => s.parent_id);
  const options = [
    ["all", "Toutes"],
    ["draft", "À générer"],
    ["needs_review", "À relire"],
    ["approved", "Validées"],
  ];
  if (originals.some((s) => active(s.status)))
    options.push(["running", "En cours"]);
  if (branches.length) options.push(["branches", "Branches"]);
  function filtered(f: string) {
    return f === "branches"
      ? branches
      : originals.filter((s) => f === "all" || group(s.status) === f);
  }
  const visible = filtered(filter).filter((s) =>
    (s.hero + " " + s.universe).toLowerCase().includes(search.toLowerCase()),
  );
  const recent = all
    .filter((s) => s.latest)
    .sort((a, b) => b.started_at.localeCompare(a.started_at));
  return (
    <>
      {!history && (
        <>
          <div className="row heading">
            <div>
              <h1>
                Mes histoires
                <svg className="rays" viewBox="0 0 42 46">
                  <path
                    d="M5 19L10 3M14 24L31 11M20 33L37 32"
                    stroke="currentColor"
                    strokeWidth="4"
                    strokeLinecap="round"
                  />
                </svg>
              </h1>
              <p>Retrouvez vos héros et préparez leurs prochaines lettres.</p>
            </div>
            <button className="primary" onClick={() => create(true)}>
              <Plus />
              Nouvelle histoire
            </button>
          </div>
          <div className="row filters">
            <div className="pills">
              {options.map(([key, title]) => (
                <button
                  key={key}
                  className={key === filter ? "chosen" : ""}
                  onClick={() => select(key)}
                >
                  {title} <small>{filtered(key).length}</small>
                </button>
              ))}
            </div>
            <div className="search">
              <Search />
              <input
                placeholder="Rechercher une histoire…"
                value={search}
                onChange={(e) => find(e.target.value)}
              />
            </div>
          </div>
          <div className="cards">
            {visible.map((s) => (
              <button
                key={s.id}
                className="card"
                onClick={() => go("story/" + s.id)}
              >
                <div className="cover">
                  <img src={asset(s.theme + ".png")} alt={s.universe} />
                </div>
                <div className="cardbody">
                  <div className="row">
                    <h2>{s.hero}</h2>
                    <Badge status={s.status} />
                  </div>
                  <p>{s.universe}</p>
                  {s.parent_id && (
                    <small>
                      Branche · {date(s.started_at || new Date().toISOString())}
                    </small>
                  )}
                  <div className="progress">
                    {Array.from({ length: 12 }, (_, i) => (
                      <i
                        key={i}
                        className={i < s.current_chapter ? "filled" : ""}
                      />
                    ))}
                  </div>
                  <div className="row footer">
                    <span>{chapters(s)}</span>
                    <ArrowUpRight />
                  </div>
                </div>
              </button>
            ))}
          </div>
          {!visible.length && <p>Aucune histoire pour cette sélection.</p>}
          {newStory && <Create close={() => create(false)} />}
        </>
      )}
      {history ? (
        <HistoryPage stories={all} />
      ) : (
        <section className="recent">
          <div className="row">
            <h2>
              <Clock3 /> Dernières générations
            </h2>
            <button className="plain link" onClick={() => go("history")}>
              Tout voir <ArrowRight />
            </button>
          </div>
          <div className="panel list">
            {!recent.length && (
              <p>
                Aucune génération pour le moment. Choisissez une histoire pour
                commencer.
              </p>
            )}
            {recent.slice(0, 3).map((s) => (
              <button key={s.id} onClick={() => go("run/" + s.latest)}>
                <img src={asset(s.theme + ".png")} />
                <b>{s.hero}</b>
                <span>{s.universe}</span>
                <div className="grow" />
                <small>{date(s.started_at)}</small>
                <span>{euro(s.cost)}</span>
                <Badge status={s.status} />
                <ChevronRight />
              </button>
            ))}
          </div>
        </section>
      )}
    </>
  );
}
function HistoryPage({ stories }: { stories: Story[] }) {
  const load = useLoad<
    (Detail["runs"][0] & { hero: string; cost: number | null })[]
  >("runs", (items) => items.some((i) => active(i.status)));
  if (!load.v || load.err) return <Loading load={load} />;
  return (
    <>
      <h1>Générations</h1>
      <p>
        Les lettres et brouillons de vos {stories.length} histoires et branches.
      </p>
      <div className="panel list">
        {!load.v.length && <p>Aucun brouillon enregistré.</p>}
        {load.v.map((r) => (
          <button key={r.id} onClick={() => go("run/" + r.id)}>
            <Mail />
            <b>
              {r.hero} · Ch. {r.number}
            </b>
            <span>{r.request.choice}</span>
            <div className="grow" />
            <small>{date(r.started_at)}</small>
            <span>{euro(r.cost)}</span>
            <Badge status={r.status} />
            <ChevronRight />
          </button>
        ))}
      </div>
    </>
  );
}
function Draw({ story, refresh }: { story: Detail; refresh: () => void }) {
  const [item, set] = useState<Drawing>(),
    [desc, edit] = useState("");
  const { act, busy, error } = useAction();
  return (
    <div className="panel">
      <h3>
        <ImagePlus /> Dessins sur papier
      </h3>
      {story.world_elements.map((i) => (
        <p className="ref" key={i.id}>
          <img src={asset(i.ref)} />
          <span>
            <b>{i.name}</b>
            <br />
            {i.description}
          </span>
        </p>
      ))}
      {item ? (
        <>
          <img className="drawing" src={asset(item.ref)} />
          <b>{item.name}</b>
          <label>
            Description à confirmer
            <textarea value={desc} onChange={(e) => edit(e.target.value)} />
          </label>
          <button
            disabled={busy || !desc.trim()}
            onClick={() =>
              act(async () => {
                await api(
                  "stories/" + story.id + "/creations/" + item.id + "/confirm",
                  { description: desc },
                );
                set(undefined);
                refresh();
              })
            }
          >
            Confirmer le dessin
          </button>
        </>
      ) : (
        <details>
          <summary>Ajouter un dessin fictif</summary>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const data = new FormData(e.currentTarget);
              act(async () => {
                const d = await api<Drawing>(
                  "stories/" + story.id + "/creations",
                  data,
                );
                set(d);
                edit(d.description);
              });
            }}
          >
            <p>
              Sans photo ni donnée personnelle. PNG, JPEG ou WebP, 8 Mo maximum.
            </p>
            <input
              required
              name="name"
              placeholder="Nom de la création"
              maxLength={60}
            />
            <input
              required
              type="file"
              name="file"
              accept="image/png,image/jpeg,image/webp"
            />
            <button disabled={busy}>Analyser</button>
          </form>
        </details>
      )}
      {error && <p className="alert">{error}</p>}
    </div>
  );
}
function StoryPage({ id }: { id: string }) {
  const health = useLoad<Health>("health");
  const load = useLoad<Detail>("stories/" + id, (s) =>
    active(s.runs[0]?.status),
  );
  const [pick, choose] = useState(0),
    [free, enter] = useState(""),
    [level, change] = useState("");
  const { act, busy, error } = useAction();
  if (!load.v || load.err) return <Loading load={load} />;
  const s = load.v,
    last = s.chapters.at(-1)!.draft,
    p = s.profile;
  const choice = pick === 2 ? free.trim() : last.choices[pick],
    body = { choice, feedback: level || p.feedback };
  const locked = busy || active(s.runs[0]?.status);
  function start(pair = false) {
    act(async () => {
      if (pair) {
        const runs = await api<{ run_id: string }[]>(
          "stories/" + id + "/compare",
          { ...body, choice: last.choices[0] },
        );
        go("compare/" + runs.map((r) => r.run_id).join("/"));
      } else {
        const r = await api<{ run_id: string }>(
          "stories/" + id + "/runs",
          body,
        );
        go("run/" + r.run_id);
      }
    });
  }
  return (
    <>
      <Back />
      <div className="storyhead">
        <img src={asset(s.theme + ".png")} />
        <div>
          <h1>{s.hero}</h1>
          <p>
            {s.universe} · {chapters(s)} · {p.level}
            {s.parent_id ? " · Branche" : ""}
          </p>
        </div>
      </div>
      <div className="columns">
        <div>
          {!!s.runs.length && (
            <div className="panel list">
              <button onClick={() => go("run/" + s.runs[0].id)}>
                <Mail />
                Dernière génération
                <div className="grow" />
                <Badge status={s.runs[0].status} />
                <ChevronRight />
              </button>
            </div>
          )}
          <div className="panel">
            <h2>
              {s.current_chapter === 12
                ? "Saison terminée"
                : "Préparer le chapitre " + (s.current_chapter + 1)}
            </h2>
            <p>{last.summary}</p>
            {s.current_chapter < 12 && (
              <>
                <h4>Quel choix a fait {s.hero} ?</h4>
                {[...last.choices, "Une autre idée"].map((c, i) => (
                  <button
                    key={i}
                    onClick={() => choose(i)}
                    className={"choice " + (pick === i ? "selected" : "")}
                  >
                    <i />
                    {c}
                  </button>
                ))}
                {pick === 2 && (
                  <input
                    maxLength={150}
                    value={free}
                    placeholder="Saisir une proposition fictive"
                    onChange={(e) => enter(e.target.value)}
                  />
                )}
                <h4>Comment s’est passée la lecture ?</h4>
                <div className="pills">
                  {Object.entries(feedback).map(([k, t]) => (
                    <button
                      key={k}
                      className={(level || p.feedback) === k ? "chosen" : ""}
                      onClick={() => change(k)}
                    >
                      {t}
                    </button>
                  ))}
                </div>
                {health.v &&
                  (health.v.paid_fallback ||
                    Object.values(health.v.providers).includes("gemini")) && (
                    <p className="notice">
                      Gemini API est activée. Des frais sont possibles, y
                      compris pour les corrections et l’archivage.
                    </p>
                  )}
                <div className="actions">
                  <button
                    className="primary"
                    disabled={locked || !choice}
                    onClick={() => start()}
                  >
                    <Sparkles />
                    Générer la lettre
                  </button>
                  <button disabled={locked} onClick={() => start(true)}>
                    <GitFork />
                    Comparer les deux choix
                  </button>
                </div>
                <small>
                  La comparaison génère deux branches indépendantes et peut
                  doubler la consommation.
                </small>
                {error && <p className="alert">{error}</p>}
              </>
            )}
          </div>
          <div className="panel">
            <h2>
              <NotebookText /> Mémoire de l’histoire
            </h2>
            <p>Révision {s.revision} · Faits validés</p>
            {s.facts.map((f) => (
              <div className="fact" key={f.id}>
                <span>{f.statement}</span>
                <b>
                  Ch.{" "}
                  {s.chapters.find((c) => c.id === f.source_chapter_id)?.number}
                </b>
              </div>
            ))}
            {s.threads.map((t) => (
              <p key={t.description}>
                À résoudre avant le chapitre {t.due} · {t.description}
              </p>
            ))}
            {s.relationships.map((r, i) => (
              <p key={i}>Relation · {r.state}</p>
            ))}
          </div>
        </div>
        <aside>
          <div className="panel">
            <h3>
              <BookOpen /> Profil de lecture
            </h3>
            <p>
              {p.level} · {p.line} mots par réplique · {p.new} nouveaux mots ·{" "}
              {p.font} pt
            </p>
            <small>
              Mots rencontrés ·{" "}
              {s.vocab_seen.map((v) => v.word).join(", ") ||
                "Aucun pour le moment"}
            </small>
          </div>
          <div className="panel">
            <h3>
              <Layers /> Références visuelles
            </h3>
            {s.characters.map((c) => (
              <p key={c.name} className="ref">
                <img src={asset(c.ref)} />
                <span>
                  <b>{c.name}</b>
                  <br />
                  {c.traits}
                </span>
              </p>
            ))}
          </div>
          <Draw story={s} refresh={load.refresh} />
        </aside>
      </div>
    </>
  );
}
function Letter({ run, it }: { run: Run; it: Iteration }) {
  const s = run.snapshot;
  return (
    <div className="letter">
      {it.pages.map((lines, i) => (
        <article key={i}>
          <div className="row">
            <b>{s.universe}</b>
            <small>
              Chapitre {run.number} · {i + 1}/2
            </small>
          </div>
          {!i && <h2>{it.draft.title}</h2>}
          <div className="scene">
            <img
              src={asset(it.assets[i].name)}
              alt={i ? "Deuxième scène" : "Première scène"}
            />
            {it.assets[i].fixture && i === 0 && s.world_elements.length > 0 && (
              <div className="inset">
                {s.world_elements.slice(0, 3).map((e) => (
                  <img key={e.id} src={asset(e.ref)} alt={e.name} />
                ))}
              </div>
            )}
          </div>
          {lines.map((l, n) =>
            l.speaker === "child" ? (
              <p
                className="child"
                style={{ fontSize: s.profile.font + "pt" }}
                key={n}
              >
                <small>À toi, {s.hero}</small>
                {l.text}
              </p>
            ) : (
              <p key={n}>{l.text}</p>
            ),
          )}
          {i === 1 && (
            <>
              {it.draft.choices.length > 0 && (
                <>
                  <h3>Que décides-tu ?</h3>
                  {it.draft.choices.map((c) => (
                    <p key={c}>□　{c}</p>
                  ))}
                </>
              )}
              <div className="paper">Dessine ton idée ici…</div>
            </>
          )}
        </article>
      ))}
    </div>
  );
}
function Review({ id }: { id: string }) {
  const load = useLoad<Run>("runs/" + id, (r) => active(r.status));
  const [index, select] = useState(""),
    [reason, setReason] = useState("");
  const { act, busy, error } = useAction();
  if (!load.v || load.err) return <Loading load={load} />;
  const r = load.v,
    s = r.snapshot;
  const it =
    r.iterations.find((i) => i.id === (index || r.selected_id)) ??
    r.iterations.at(-1);
  function send(action: string) {
    act(async () => {
      await api(
        "runs/" + id + "/" + action,
        action === "approve"
          ? { expected_revision: r.base_revision, iteration_id: it?.id }
          : action === "reject"
            ? { comment: reason }
            : {},
      );
      load.refresh();
    });
  }
  const partial = Object.values(r.request.providers).includes("demo");
  return (
    <>
      <Back path={"story/" + s.id}>
        {s.hero} · {s.universe}
      </Back>
      <div className="row">
        <h1>Chapitre {r.number}</h1>
        <Badge status={r.status} />
      </div>
      <p>
        {r.request.choice} · {r.duration.toFixed(1)} s · {r.calls.length} appels
        · Coût API {euro(r.cost)}
      </p>
      {r.calls.some((c) => c.provider === "antigravity") && (
        <p>Antigravity · usage de l’abonnement · coût marginal inconnu</p>
      )}
      {r.calls.some(
        (c) =>
          c.provider === "gemini" &&
          r.request.providers.text === "antigravity" &&
          ["architect", "writer", "text_review", "archivist"].includes(c.stage),
      ) && (
        <p className="alert">
          Basculement autorisé vers Gemini API · consulter les coûts du journal.
        </p>
      )}
      {partial && (
        <p className="notice">
          {Object.values(r.request.providers).every((v) => v === "demo")
            ? "Simulation complète"
            : "Simulation partielle"}{" "}
          ·{" "}
          {Object.entries(r.request.providers)
            .map(([k, v]) => modes[k] + " – " + v)
            .join(" · ")}
        </p>
      )}
      {active(r.status) && (
        <div className="panel row">
          <LoaderCircle className="spin" />
          <b>
            {r.stage} · Passage {r.attempt || 1}
          </b>
          <div className="grow" />
          <button onClick={() => send("cancel")} disabled={busy}>
            Annuler
          </button>
        </div>
      )}
      {(r.error || error) && <p className="alert">{error || r.error}</p>}
      {(r.status === "failed" ||
        r.status === "cancelled" ||
        r.status === "interrupted") && (
        <button onClick={() => go("story/" + s.id)}>Revenir aux choix</button>
      )}
      <details className="panel journal" open={active(r.status)}>
        <summary>
          <Activity /> Journal des agents · {r.calls.length} appels
        </summary>
        {r.calls.map((c, i) => (
          <div className="fact" key={i}>
            <span>
              <b>{titles[c.stage]}</b> · {c.provider} / {c.model}
              <br />
              {c.billing_mode} · {c.status} ·{" "}
              {(c.duration_ms / 1000).toFixed(2)} s
              {c.usage.total_tokens != null &&
                " · " + c.usage.total_tokens + " tokens"}
              {c.usage.input_tokens != null &&
                " · entrée " +
                  c.usage.input_tokens +
                  " / sortie " +
                  c.usage.output_tokens}
            </span>
            <span>
              {euro(c.estimated_eur)}
              {c.provider === "antigravity" && (
                <small> · Équivalent API {euro(c.equivalent_eur)}</small>
              )}
            </span>
          </div>
        ))}
      </details>
      {it && (
        <>
          <div className="row">
            <div className="pills">
              {r.iterations.map((i) => (
                <button
                  key={i.id}
                  className={it.id === i.id ? "chosen" : ""}
                  onClick={() => select(i.id)}
                >
                  Version {i.number} · {i.report.total}/100
                </button>
              ))}
            </div>
            <button onClick={() => window.print()}>
              <Printer />
              Imprimer / PDF
            </button>
          </div>
          <div className="columns preview">
            <Letter run={r} it={it} />
            <aside>
              <div className="panel">
                <h2>
                  <ShieldCheck /> {it.report.total} / 100
                </h2>
                <p>
                  {!it.report.safe
                    ? "Version bloquée"
                    : it.report.passed
                      ? "Seuil atteint"
                      : "Sous le seuil"}{" "}
                  · Sécurité {it.report.safety_pass ? "validée" : "refusée"}
                </p>
                {Object.entries(it.report.scores).map(([k, v]) => (
                  <div className="score" key={k}>
                    <span>{titles[k]}</span>
                    <meter min={0} max={10} value={v} />
                    <b>{v}/10</b>
                  </div>
                ))}
                <p>
                  Nouveaux mots · {it.report.vocab.new.join(", ") || "Aucun"}
                </p>
                <small>
                  Indicateur éditorial, sans valeur de diagnostic pédagogique.
                </small>
                {it.report.issues.map((v, i) => (
                  <div className="alert" key={i}>
                    <b>{v.reason}</b>
                    {v.quote && <p>« {v.quote} »</p>}
                    {v.fact_id && (
                      <small>
                        Fait {v.fact_id} · Chapitre{" "}
                        {
                          s.chapters.find((c) => c.id === v.source_chapter_id)
                            ?.number
                        }{" "}
                        ({v.source_chapter_id})
                      </small>
                    )}
                    <div>{v.correction}</div>
                  </div>
                ))}
              </div>
              {r.status === "needs_review" && (
                <div className="panel">
                  <h3>Validation humaine</h3>
                  <p>La validation met à jour la mémoire de {s.hero}.</p>
                  <button
                    className="primary"
                    disabled={busy || !it.report.safe}
                    onClick={() => send("approve")}
                  >
                    <Check />
                    {busy ? "Traitement…" : "Valider la version " + it.number}
                  </button>
                  <details>
                    <summary>Rejeter le brouillon</summary>
                    <input
                      placeholder="Motif facultatif"
                      value={reason}
                      onChange={(e) => setReason(e.target.value)}
                    />
                    <button disabled={busy} onClick={() => send("reject")}>
                      Confirmer le rejet
                    </button>
                  </details>
                </div>
              )}
              {r.status === "approved" && (
                <button onClick={() => go("story/" + s.id)}>
                  Voir la mémoire actualisée <ArrowRight />
                </button>
              )}
              <div className="panel">
                <h3>Illustrations</h3>
                <p>
                  {it.assets[0].fixture
                    ? "Images fixes de démonstration. Les dessins sont montrés en médaillon sur la première scène."
                    : "Scènes générées avec références."}
                </p>
                {s.world_elements.map((e) => (
                  <img
                    key={e.id}
                    className="drawing"
                    src={asset(e.ref)}
                    alt={e.name}
                  />
                ))}
                {it.assets.map((a, i) => (
                  <details key={i}>
                    <summary>
                      Scène {i + 1} · {a.refs.length} références
                    </summary>
                    {a.refs.map((n) => (
                      <img key={n} className="drawing" src={asset(n)} />
                    ))}
                  </details>
                ))}
              </div>
            </aside>
          </div>
        </>
      )}
    </>
  );
}
function Branch({ id }: { id: string }) {
  const load = useLoad<Run>("runs/" + id, (r) => active(r.status));
  if (!load.v || load.err) return <Loading load={load} />;
  const r = load.v,
    it =
      r.iterations.find((i) => i.id === r.selected_id) ?? r.iterations.at(-1);
  return (
    <div className="panel">
      <Badge status={r.status} />
      <h2>{r.request.choice}</h2>
      <p>
        {r.stage} · Révision initiale {r.base_revision} · {euro(r.cost)}
      </p>
      {r.error && <p className="alert">{r.error}</p>}
      {it && (
        <>
          <img className="wide" src={asset(it.assets[0].name)} />
          <h3>
            {it.draft.title} · {it.report.total}/100
          </h3>
          <b>{it.plan.consequence}</b>
          {it.draft.segments.map((v, i) => (
            <p key={i}>{v.text}</p>
          ))}
          <p>{it.draft.choices.join(" / ")}</p>
        </>
      )}
      <button onClick={() => go("run/" + id)}>
        Ouvrir cette branche
        <ArrowRight />
      </button>
    </div>
  );
}
function SettingsPage({ health: h }: { health: Health }) {
  return (
    <>
      <Back />
      <h1>Configuration</h1>
      <p>
        Diagnostic local · Modifier le fichier .env à la racine puis relancer le
        serveur.
      </p>
      <div className="panel">
        {Object.entries(h.providers).map(([k, v]) => (
          <div key={k} className="fact">
            {modes[k]}
            <b>{v}</b>
          </div>
        ))}
        <div className="fact">
          PostgreSQL<b>{h.database ? "Connecté" : "Indisponible"}</b>
        </div>
        <div className="fact">
          Supabase
          <b>
            {h.supabase === null
              ? "Non configuré"
              : h.supabase
                ? "Connecté"
                : "Hors connexion"}
          </b>
        </div>
        <div className="fact">
          Antigravity CLI<b>{h.agy ? "Installé" : "Absent"}</b>
        </div>
        <div className="fact">
          Clé Gemini API<b>{h.gemini_key ? "Présente" : "Absente"}</b>
        </div>
        <div className="fact">
          Basculement payant<b>{h.paid_fallback ? "Autorisé" : "Désactivé"}</b>
        </div>
        {h.errors.map((e) => (
          <p key={e} className="alert">
            {e}
          </p>
        ))}
      </div>
    </>
  );
}
function App() {
  const [hash, set] = useState(location.hash);
  useEffect(() => {
    const route = () => set(location.hash);
    addEventListener("hashchange", route);
    return () => removeEventListener("hashchange", route);
  }, []);
  const [page, id, b] = hash.slice(2).split("/");
  const load = useLoad<Health>("health");
  return (
    <>
      <Header page={page} health={load.v} />
      <main className="wrap" key={hash}>
        {page === "settings" ? (
          load.v ? (
            <SettingsPage health={load.v} />
          ) : (
            <Loading load={load} />
          )
        ) : page === "story" ? (
          <StoryPage id={id} />
        ) : page === "run" ? (
          <Review id={id} />
        ) : page === "compare" ? (
          <>
            <Back />
            <h1>Deux chemins possibles</h1>
            <p>
              Chaque branche garde sa propre mémoire. L’histoire d’origine reste
              intacte.
            </p>
            <div className="pair">
              <Branch id={id} />
              <Branch id={b} />
            </div>
          </>
        ) : (
          <Library history={page === "history"} />
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
