import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Check,
  ImagePlus,
  LoaderCircle,
  PencilLine,
  Sparkles,
  X,
} from "lucide-react";
import { api, asset, type Detail, type Drawing } from "./api";

const worlds = {
  castle: ["Le Royaume des Brumes", "Retrouver la couronne perdue"],
  forest: ["La Forêt des Murmures", "Aider le renard à retrouver son ombre"],
  sea: ["Le Secret des Océans", "Déchiffrer la carte de la baleine"],
  space: ["Les Gardiens des Étoiles", "Découvrir qui envoie le signal"],
};
const reading = {
  starting: "Je déchiffre",
  steady: "Je lis avec un adulte",
  fluent: "Je lis facilement",
};
const steps = ["Le héros", "L’aventure", "Le dessin"];
const empty = {
  hero: "",
  age: 8,
  level: "CE1",
  reading: "steady",
  length: 500,
  interests: "",
  personality: "Curiosité",
  tone: "Mystère",
  theme: "castle" as keyof typeof worlds,
  quest: "",
};
type Picture = { file?: File; name: string; description: string };
const blank: Picture = { name: "", description: "" };
const attach = (data: FormData, picture: Picture) => {
  if (picture.file) {
    data.set("file", picture.file);
    data.set("name", picture.name.trim());
    data.set("description", picture.description.trim());
  }
};

export function Length({
  value,
  change,
}: {
  value: number;
  change: (n: number) => void;
}) {
  return (
    <fieldset>
      <legend>Quelle longueur pour la lettre ?</legend>
      <div className="options">
        {[350, 500, 700].map((n) => (
          <button
            type="button"
            key={n}
            aria-pressed={value === n}
            onClick={() => change(n)}
          >
            {n} mots
          </button>
        ))}
      </div>
    </fieldset>
  );
}

function Upload({
  value,
  change,
}: {
  value: Picture;
  change: (d: Picture) => void;
}) {
  const [src, preview] = useState(""),
    [error, fail] = useState(""),
    [hover, setHover] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => {
    if (!value.file) {
      preview("");
      return;
    }
    const url = URL.createObjectURL(value.file);
    preview(url);
    return () => URL.revokeObjectURL(url);
  }, [value.file]);
  function pick(file?: File) {
    if (!file) return;
    if (
      !["image/png", "image/jpeg", "image/webp"].includes(file.type) ||
      file.size > 8000000
    ) {
      fail("Sélectionnez un PNG, JPEG ou WebP de moins de 8 Mo.");
      return;
    }
    fail("");
    change({ ...value, file });
  }
  return (
    <div className="upload">
      <input
        hidden
        ref={input}
        aria-label="Fichier du dessin"
        type="file"
        accept="image/png,image/jpeg,image/webp"
        onChange={(e) => {
          pick(e.target.files?.[0]);
          e.target.value = "";
        }}
      />
      <button
        type="button"
        className={"drop " + (hover ? "hovered" : "")}
        onDragOver={(e) => {
          e.preventDefault();
          setHover(true);
        }}
        onDragLeave={() => setHover(false)}
        onDrop={(e) => {
          e.preventDefault();
          setHover(false);
          pick(e.dataTransfer.files[0]);
        }}
        onClick={() => input.current?.click()}
      >
        {src ? (
          <>
            <img alt="Aperçu du dessin" src={src} />
            <span>Remplacer le dessin</span>
          </>
        ) : (
          <>
            <ImagePlus />
            <span>Ajouter un dessin</span>
            <small>Glissez une image ici ou cliquez pour la choisir</small>
            <small>PNG, JPEG ou WebP · 8 Mo max.</small>
          </>
        )}
      </button>
      {error && (
        <p role="alert" className="alert">
          {error}
        </p>
      )}
      {value.file && (
        <>
          <button
            type="button"
            className="plain link"
            onClick={() => {
              change(blank);
              fail("");
            }}
          >
            <X /> Retirer
          </button>
          <label>
            Quel nom lui a donné l’enfant ?
            <input
              required
              maxLength={60}
              value={value.name}
              placeholder="Pico, le dragon à pois"
              onChange={(e) => change({ ...value, name: e.target.value })}
            />
          </label>
          <label>
            Que représente ce dessin et que peut-il faire ?
            <textarea
              required
              maxLength={500}
              rows={3}
              value={value.description}
              placeholder="Un petit dragon bleu qui peut allumer les étoiles en éternuant."
              onChange={(e) =>
                change({ ...value, description: e.target.value })
              }
            />
          </label>
        </>
      )}
    </div>
  );
}

export function Create({ go }: { go: (path?: string) => void }) {
  const [step, advance] = useState(0),
    [profile, set] = useState(empty),
    [picture, change] = useState<Picture>(blank);
  const [busy, wait] = useState(false),
    [error, fail] = useState("");
  function update(values: Partial<typeof empty>) {
    set((p) => ({ ...p, ...values }));
  }
  function move(n: number) {
    advance(n);
    fail("");
    window.scrollTo(0, 0);
  }
  async function submit() {
    if (busy) return;
    if (!profile.hero.trim()) return fail("Indiquez le prénom du héros.");
    if (step < 2) return move(step + 1);
    if (picture.file && (!picture.name.trim() || !picture.description.trim()))
      return fail("Donnez un nom et un rôle au dessin.");
    wait(true);
    fail("");
    try {
      const data = new FormData();
      data.set("profile", JSON.stringify(profile));
      attach(data, picture);
      const r = await api<{ run_id: string }>("stories/start", data);
      go("run/" + r.run_id);
    } catch (e) {
      fail((e as Error).message);
      wait(false);
    }
  }
  return (
    <div className="creator">
      <button className="plain back" disabled={busy} onClick={() => go()}>
        <ArrowLeft />
        Bibliothèque
      </button>
      <div className="row">
        <h1>Nouvelle histoire</h1>
        <div className="steps">
          {steps.map((label, i) => (
            <button
              type="button"
              key={label}
              disabled={i > step || busy}
              className={"plain " + (i === step ? "current" : "")}
              onClick={() => move(i)}
            >
              <span>{i < step ? <Check /> : i + 1}</span>
              {label}
            </button>
          ))}
        </div>
      </div>
      <div className="columns">
        <form
          className="panel"
          onSubmit={(e) => {
            e.preventDefault();
            submit();
          }}
        >
          {step === 0 ? (
            <>
              <h2>Qui va vivre cette aventure ?</h2>
              <p>
                Recopiez les réponses imaginées sur papier. Utilisez un profil
                fictif.
              </p>
              <div className="identity">
                <label>
                  Prénom du héros
                  <input
                    required
                    autoFocus
                    maxLength={32}
                    placeholder="Lou"
                    value={profile.hero}
                    onChange={(e) => update({ hero: e.target.value })}
                  />
                </label>
                <label>
                  Âge
                  <select
                    value={profile.age}
                    onChange={(e) => update({ age: +e.target.value })}
                  >
                    {[6, 7, 8, 9, 10, 11, 12].map((n) => (
                      <option key={n} value={n}>
                        {n} ans
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Classe
                  <select
                    value={profile.level}
                    onChange={(e) => update({ level: e.target.value })}
                  >
                    {["CP", "CE1", "CE2", "CM1", "CM2", "6e"].map((t) => (
                      <option key={t}>{t}</option>
                    ))}
                  </select>
                </label>
              </div>
              <label>
                Qu’est-ce qui passionne {profile.hero || "le héros"} ?
                <input
                  value={profile.interests}
                  maxLength={150}
                  onChange={(e) => update({ interests: e.target.value })}
                  placeholder="Les dinosaures, le foot, la musique…"
                />
              </label>
              <fieldset>
                <legend>Comment se passe la lecture ?</legend>
                <div className="options">
                  {Object.entries(reading).map(([v, t]) => (
                    <button
                      type="button"
                      key={v}
                      aria-pressed={profile.reading === v}
                      onClick={() => update({ reading: v })}
                    >
                      {t}
                    </button>
                  ))}
                </div>
              </fieldset>
              <Length
                value={profile.length}
                change={(length) => update({ length })}
              />
            </>
          ) : step === 1 ? (
            <>
              <h2>Où part {profile.hero} ?</h2>
              <p>Choisissez le monde où commence la première lettre.</p>
              <div className="worlds">
                {Object.entries(worlds).map(([key, [title]]) => (
                  <button
                    key={key}
                    type="button"
                    aria-pressed={profile.theme === key}
                    onClick={() =>
                      update({ theme: key as keyof typeof worlds })
                    }
                  >
                    <img src={asset(key + ".png")} alt="" />
                    {title}
                  </button>
                ))}
              </div>
              <div className="pair">
                <label>
                  Sa plus grande qualité ?
                  <select
                    value={profile.personality}
                    onChange={(e) => update({ personality: e.target.value })}
                  >
                    {[
                      "Curiosité",
                      "Courage",
                      "Inventivité",
                      "Gentillesse",
                      "Patience",
                    ].map((t) => (
                      <option key={t}>{t}</option>
                    ))}
                  </select>
                </label>
                <label>
                  Quelle ambiance ?
                  <select
                    value={profile.tone}
                    onChange={(e) => update({ tone: e.target.value })}
                  >
                    {[
                      "Mystère",
                      "Humour",
                      "Aventure",
                      "Poésie",
                      "Tendresse",
                    ].map((t) => (
                      <option key={t}>{t}</option>
                    ))}
                  </select>
                </label>
              </div>
              <label>
                Quelle mission aimerait accomplir {profile.hero} ?
                <input
                  maxLength={150}
                  value={profile.quest}
                  onChange={(e) => update({ quest: e.target.value })}
                  placeholder={worlds[profile.theme][1]}
                />
              </label>
            </>
          ) : (
            <>
              <h2>Un dessin à faire vivre ?</h2>
              <p>
                Ajoutez le dessin fictif d’un objet ou d’un compagnon imaginé
                par l’enfant. Son nom et son pouvoir guideront le récit. Cette
                étape est facultative.
              </p>
              <Upload value={picture} change={change} />
              <small>
                Uniquement un dessin, sans portrait, signature ni information
                personnelle. Vérifiez le contenu avant de lancer la rédaction.
              </small>
            </>
          )}
          {error && (
            <p className="alert" role="alert">
              {error}
            </p>
          )}
          <div className="actions">
            {step > 0 && (
              <button
                type="button"
                disabled={busy}
                onClick={() => move(step - 1)}
              >
                <ArrowLeft />
                Retour
              </button>
            )}
            <button
              key={step}
              type="submit"
              className="primary"
              disabled={busy}
            >
              {step < 2 ? (
                <>
                  Continuer <ArrowRight />
                </>
              ) : busy ? (
                <>
                  <LoaderCircle className="spin" />
                  Création…
                </>
              ) : (
                <>
                  <Sparkles />
                  Créer la première lettre
                </>
              )}
            </button>
          </div>
        </form>
        <aside className="panel recap">
          <img
            src={asset(profile.theme + ".png")}
            alt={worlds[profile.theme][0]}
          />
          <div>
            <small>CHAPITRE 1 SUR 12</small>
            <h2>{profile.hero || "Votre héros"}</h2>
            <p>{worlds[profile.theme][0]}</p>
            <div className="fact">
              <BookOpen />
              {profile.age} ans · {profile.level} · {profile.length} mots
            </div>
            {profile.interests && (
              <div className="fact">
                <Sparkles />
                {profile.interests}
              </div>
            )}
            <div className="fact">
              <PencilLine />
              {profile.quest || worlds[profile.theme][1]}
            </div>
            {picture.name && (
              <div className="fact">
                <ImagePlus />
                {picture.name}
              </div>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}

export function Draw({
  story,
  refresh,
  disabled,
  onPending,
}: {
  story: Detail;
  refresh: () => void;
  disabled: boolean;
  onPending: (v: boolean) => void;
}) {
  const [picture, change] = useState<Picture>(blank),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  useEffect(() => onPending(!!picture.file), [picture.file, onPending]);
  async function confirm() {
    if (!picture.file || busy) return;
    wait(true);
    fail("");
    try {
      const data = new FormData();
      attach(data, picture);
      const path = "stories/" + story.id + "/creations";
      const d = await api<Drawing>(path, data);
      await api(path + "/" + d.id + "/confirm", {
        description: picture.description,
      });
      change(blank);
      refresh();
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  }
  return (
    <section className="panel art">
      <h3>
        <ImagePlus /> Dessins de l’enfant
      </h3>
      <p>
        Un dessin fictif peut devenir un objet ou un personnage de la prochaine
        lettre.
      </p>
      {story.world_elements.map((i) => (
        <div key={i.id} className="ref">
          <img src={asset(i.ref)} alt={i.name} />
          <span>
            <b>{i.name}</b>
            <br />
            {i.description}
          </span>
        </div>
      ))}
      {story.current_chapter < 12 && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            confirm();
          }}
        >
          <fieldset disabled={disabled || busy}>
            <Upload value={picture} change={change} />
            {picture.file && (
              <button
                className="primary"
                disabled={!picture.name.trim() || !picture.description.trim()}
              >
                <Check />
                {busy ? "Envoi…" : "Confirmer le dessin"}
              </button>
            )}
          </fieldset>
        </form>
      )}
      {error && <p className="alert">{error}</p>}
    </section>
  );
}
