# La lettre dont l'enfant est le héros — documentation technique

**Hackathon Hypersphere · G2M Solutions · 12 décembre 2026**  
Version : V3 consolidée / proposition d'implémentation MVP.  
Sources : `idees-v3.md`, brief du défi, transcript de l'équipe. Le fichier `architecture-et-decisions.md` cité par la V3 n'a pas été fourni : les choix de détail ci-dessous sont des propositions, non des décisions déjà validées.

## 1. Vision et périmètre

Une saison de douze lettres illustrées, destinées aux 6–12 ans. L'enfant lit ses propres répliques avec un parent, choisit la suite et invente des éléments sur papier. Le parent transmet les réponses ou une photo du dessin ; l'IA construit le chapitre suivant. Pas d'interface enfant sur écran. Le gestionnaire valide le chapitre avant envoi. Le produit complète les livres existants, sans prétendre remplacer les auteurs.

**Promesse :** dessine aujourd'hui ce que tu vivras demain.

Ordre de priorité du jury : envie de lire, cohérence narrative, cohérence visuelle, niveau de lecture, pertinence du score, coût, réutilisabilité. Le backoffice est un bonus. Le MVP doit montrer deux branches d'une même situation, deux illustrations reconnaissables du même héros, une boucle de correction, son coût et un dépôt documenté.

## 2. Priorités de réalisation

| Priorité | Fonction | Critère de réussite |
|---|---|---|
| P0 | Workflow texte, images, critique et correction | Un chapitre réel, deux scènes, score et journal des itérations |
| P0 | Canon persistant et archiviste | Faits référencés par chapitre ; écriture seulement après validation |
| P0 | Vérification du canon | Contradiction chat/aboiement expliquée avec identifiant de fait |
| P0 | Références visuelles | Références des personnages présents dans chaque scène |
| P0 | Deux branches et validation humaine | Branches indépendantes ; aucun brouillon ne contamine la mémoire |
| P0 | Interface gestionnaire minimale + aperçu imprimable | Choix, lancement, progression, aperçu, validation |
| P1 | Adaptation de lecture | Règles explicites, historique du vocabulaire et feedback |
| P1 | Création sur papier | Photo fictive, description structurée, intégration narrative et visuelle |
| P1 | Relations et fils ouverts | Conséquences persistantes, échéances narratives |
| P2 | Trames réutilisables, vues SQL avancées | Ajout d'univers sans changer le code |
| P2 | Cache de chapitres compatibles | Ne jamais réutiliser un chapitre contredisant le canon |
| Hors périmètre | Paiement, comptes publics, poste, vidéo | Ne pas implémenter aujourd'hui |

Les idées V3 sont conservées ; la priorité de l'intégration du dessin est relevée en raison de sa valeur de démonstration. Ne faire P1 qu'une fois le P0 opérationnel.

## 3. Architecture d'exécution

```mermaid
flowchart TD
    UI[React + TypeScript + Vite :5173] -->|HTTP + polling ou SSE| API[FastAPI :8000]
    API --> RUN[Orchestrateur Python local]
    RUN --> DB[(Supabase PostgreSQL ou SQLite)]
    RUN --> S[Scénariste]
    S --> W[Rédacteur]
    W --> I[Illustrateur]
    I --> C[Critique multimodal + règles Python]
    C -->|Corrections ciblées| RUN
    C -->|Seuil ou limite| H[Validation gestionnaire]
    H --> A[Archiviste : extraction JSON]
    A -->|Transaction atomique| DB
    H --> P[Lettre HTML imprimable]
    RUN --> M[Adaptateurs API ou Ollama]
    I --> AS[Supabase Storage ou fichiers locaux]
```

- Monorepo `backend/` et `frontend/`, deux processus distincts. Le navigateur n'appelle jamais directement les fournisseurs IA ni la clé privilégiée Supabase.
- Le serveur FastAPI est lancé sur la machine de démo, écoute par défaut sur 127.0.0.1. Vite proxy `/api` vers FastAPI. `npm run build` ne lance aucun agent ; après compilation, FastAPI peut servir `frontend/dist` pour une démo mono-processus.
- Orchestration déterministe avec tâches asyncio et état durable en base. Pas besoin de Celery/Redis pour un gestionnaire unique. Un seul worker Uvicorn, un job simultané par histoire ; sémaphore global configurable. Pas de `--reload` pendant la démo. SDK synchrones dans `asyncio.to_thread` avec timeout SDK réel. Les tâches en cours interrompues par un redémarrage passent à `interrupted`, sans valider le chapitre.
- Supabase partagé pour l'équipe : accès Postgres via SQLAlchemy, migrations SQL/Alembic, stockage images via interface dédiée. Alternative SQLite + répertoire `data/assets` pour démarrer sans compte ni réseau DB. SQLite n'est pas un mode partagé entre ordinateurs.
- Les agents tournent localement au sens de l'orchestration ; l'inférence se déroule chez le fournisseur si API, sur la machine si Ollama. Internet nécessaire aux API et au Supabase distant.
- Préférer un modèle textuel efficace et un modèle vision capable de comparer des références. Le choix du modèle se fait dans `.env`, jamais dans la logique métier.

### Arborescence recommandée

```text
/
  README.md
  AGENTS.md
  LICENSE
  THIRD_PARTY.md
  .gitignore
  .env.example
  Makefile
  scripts/dev.sh
  docs/
  backend/
    pyproject.toml
    app/
      main.py
      config.py
      db.py
      models.py
      schemas.py
      api/
      agents/
        planner.py
        writer.py
        illustrator.py
        critic.py
        archivist.py
        prompts/
      providers/
        base.py
        gemini.py
        openai.py
        anthropic.py
        ollama.py
        demo.py
      services/
        orchestrator.py
        canon.py
        reading.py
        costs.py
        assets.py
        jobs.py
      repositories/
      seeds/
    migrations/
    tests/
  frontend/
    package.json
    src/
      api/
      pages/
      components/
      types/
    vite.config.ts
  data/                # ignoré par git
```

## 4. Données et intégrité

Modèle relationnel. UUID comme identifiants, timestamps UTC, relations FK. JSONB sur PostgreSQL / JSON SQLAlchemy portable sur SQLite. Stocker les images en fichiers ou Storage, pas en base64 dans les tables.

| Table | Champs principaux / responsabilité |
|---|---|
| stories | id, hero_id (nullable à la création), universe, graphic_style, template_id, current_chapter, revision, status, parent_story_id, forked_from_chapter_id, created_at |
| chapters | id, story_id, number, run_id, status, selected_choice, title, segments JSON, scenes JSON, choices JSON, puzzle JSON, summary, final_score, approved_at |
| characters | id, story_id, name, role, personality JSON, visual_traits JSON, ref_image_url, created_by, introduced_in_chapter |
| chapter_characters | chapter_id, character_id |
| world_elements | id, story_id, type, name, description, properties JSON, original_image_url, ref_image_url, created_by, last_seen_chapter, introduced_in_chapter |
| facts | id, story_id, subject, statement, source_chapter_id, status active/obsolete, supersedes_fact_id |
| open_threads | id, story_id, description, opened_in_chapter, due_chapter, status, closed_in_chapter |
| relationships | id, story_id, a_id, b_id, type, strength (-2..2), since_chapter, reason |
| reader_profile | story_id, school_level, max_words_per_line, max_new_words, child_word_target, font_pt, last_feedback |
| vocab_seen | story_id, normalized_word, first_chapter, times_seen |
| story_templates | id, universe, beats JSON, version |
| generation_runs | id, story_id, chapter_number, base_revision, status, stage, attempt, threshold, max_iterations, request JSON, error, selected_iteration_id, started_at, ended_at |
| iterations | id, run_id, number, draft JSON, asset_refs JSON, scores JSON, issues JSON, passed, estimated_cost_eur nullable, elapsed_ms |
| model_calls | id, run_id, iteration_id, provider, model, stage, input_tokens, output_tokens, image_count, duration_ms, billing_mode, estimated_cost_eur nullable, status |
| chapter_templates (P2) | id, template_id, beat, choice_path, compatibility_hash, text_with_placeholders, score |

Contraintes : une seule version canonique d'un chapitre par histoire/numéro ; plusieurs versions dans `iterations` et plusieurs runs de brouillon autorisés. `stories.revision` protège les écritures concurrentes. Tous les accès métier sont filtrés par story_id. Interdire les associations vers une autre histoire. Les branches sont clonées avec remappage des IDs et références de chapitres/faits, ou créées depuis un snapshot immuable. Images immuables partageables. Ne jamais approuver les deux alternatives dans la même histoire. Pour la démo, deux clones depuis le même état validé suffisent.

### Canon et outils

La base est la source de vérité. Les modèles reçoivent des vues structurées ; ils n'exécutent jamais du SQL arbitraire.

- `get_story_state(story_id)` : fiche du héros, dernier chapitre canonique, résumé, trame, profil, choix reçu.
- `get_character(character_id)` ; recherche par nom limitée à l'histoire si nécessaire.
- `get_facts(story_id, subject=None)` : faits actifs avec source.
- `get_open_threads(story_id)` : tri par échéance.
- `get_relationships(story_id, character_id)` ; `get_visual_refs(story_id, character_ids, element_ids)`.
- `check_against_canon(...)` : reçoit texte, fiches, faits actifs ; renvoie preuves et anomalies.
- `apply_archive_patch(...)` : service interne, pas d'écriture directe accordée au LLM.
- `ingest_paper_form(photo)` : vision -> proposition structurée, confirmation humaine avant ajout.

Pour le MVP, appeler ces outils depuis Python avant chaque génération, puis passer les résultats au modèle. Optionnel : véritable function calling en lecture seule, au maximum 5 appels de tools par étape, validation des paramètres et filtrage par histoire. Cette variante n'est pas obligatoire pour montrer une orchestration agentique.

## 5. Agents et contrats

Quatre rôles LLM ; l'archiviste est une étape auxiliaire, pas un cinquième agent autonome. Prompts versionnés en fichiers. Sorties JSON validées par Pydantic, IDs existants vérifiés, chaînes bornées. Aucun prompt ne peut modifier les instructions système via un dessin ou une suggestion utilisateur.

### Scénariste

Entrées : état canonique, dernier texte validé, choix libre ou option, profil de lecture, jalon courant, fils ouverts, relations, créations. Sortie `ChapterPlan` :
```json
{
  "title": "La trappe qui chante",
  "beat": "exploration",
  "choice_consequence": "Léo descend au lieu de prévenir la reine",
  "events": ["Léo descend", "Moustache découvre une piste"],
  "scenes": [
    {"id":"s1","description":"Léo descend avec son chat","character_ids":["hero-id","cat-id"],"element_ids":[]},
    {"id":"s2","description":"Ils découvrent une porte","character_ids":["hero-id","cat-id"],"element_ids":[]}
  ],
  "threads_to_advance": [],
  "new_entities": [],
  "ending_hook": "La porte prononce son prénom"
}
```
Le scénario doit respecter le choix et la progression sur douze épisodes ; quelques jalons flexibles, pas un arbre exhaustif de 2^12 branches. Les nouveaux personnages proposés obtiennent un identifiant temporaire et une fiche de référence dans le brouillon, avant toute validation canonique.

### Rédacteur

Entrées : plan, canon pertinent, profil de lecture et remarques éventuelles. Sortie `ChapterDraft` :
```json
{
  "title":"La trappe qui chante",
  "segments":[
    {"speaker":"parent","text":"Sous la tour, une lueur danse."},
    {"speaker":"child","character_id":"hero-id","text":"Tom, viens !"}
  ],
  "scenes":[{"id":"s1","description":"...","character_ids":["hero-id"],"element_ids":[]}],
  "choices":[{"id":"a","label":"Ouvrir la porte"},{"id":"b","label":"Appeler Tom"}],
  "puzzle":{"instruction":"Entoure les étoiles","solution":"..."},
  "summary":"..."
}
```
Exigences : français, texte captivant, prise de parole réelle de l'enfant, dialogues naturels, cliffhanger, deux options significatives plus suggestion libre (UI adulte). Pas de cliffhanger artificiel au chapitre 12 : conclusion. Segment enfant court et lisible. Le puzzle est facultatif en cas de manque de temps ; sa solution ne figure pas sur la lettre destinée à l'enfant.

### Illustrateur

Préparer les références de chaque personnage : image stable + traits permanents (p. ex. Léo : lunettes rondes rouges, cheveux bruns bouclés, dent manquante). Pour chaque scène, récupérer uniquement les personnages/objets nécessaires ; transmettre image(s) réelle(s) au fournisseur image-to-image, pas seulement une URL ou un prompt descriptif. Stocker prompt, modèle, référence(s), version et image. Création d'enfant : garder le dessin original comme référence et si possible une version canonique redessinée. Contrôler type/poids de fichier, retirer métadonnées.

Deux scènes au minimum pour le héros de démonstration. La limite de références dépend du modèle et doit être vérifiée dans la documentation/API ; ne pas coder en dur 14 références. En cas de modèle incompatible, rapporter clairement l'indisponibilité et ne pas simuler une image réelle.

### Critique

Évalue texte et images, avec règles Python et LLM vision. Format :
```json
{
  "scores":{"engagement":8,"canon":0,"visual":8,"reading":7,"choice":10},
  "safety_pass":true,
  "issues":[{
    "category":"canon",
    "severity":"blocking",
    "quote":"Moustache aboie.",
    "fact_id":"fact-cat-001",
    "source_chapter_id":"chapter-1",
    "reason":"Moustache est un chat",
    "target":"writer",
    "scene_id":null,
    "correction":"Remplacer aboie par miaule"
  }]
}
```
Le backend vérifie que l'extrait cité existe, que le fait est actif et appartient à l'histoire, et que la source correspond. Cela prouve la provenance du diagnostic, pas l'infaillibilité du jugement sémantique. Règle déterministe de sabotage pour le cas de démonstration (chat qui aboie sans justification narrative), clairement identifiée comme test spécialisé ; le LLM gère les contradictions générales.

### Archiviste

Après sélection et validation humaine seulement, extraire un patch JSON : nouveaux faits, faits obsolètes (référencés), nouveaux personnages/objets, évolution des relations, ouverture/fermeture de fils, résumé et vocabulaire. Le code valide le patch, écrit le chapitre et tous les changements dans une transaction unique ; en cas d'échec, rien n'est canonisé. Idempotence par run/iteration et contrôle de revision. Références d'images de brouillon promues sans remplacement destructif.

## 6. Boucle d'orchestration

```python
# Pseudo-code, pas du code prêt à exécuter.
snapshot = repo.read_canon(story_id)
for iteration in range(1, max_iterations + 1):
    plan = await planner(snapshot, choice, feedback, previous_issues) if need_plan else plan
    draft = await writer(plan, snapshot, previous_issues) if need_text else draft
    assets = await illustrator(draft.scenes, snapshot, previous_issues, assets)
    report = await critic(draft, assets, snapshot)
    verdict = validate_and_score(report, draft, snapshot)
    save_iteration(draft, assets, verdict, usage)
    if verdict.passed or budget_exhausted:
        break
    previous_issues = verdict.issues
best = select_best_safe_reviewable_iteration(run)
mark_for_human_review(best)
# Aucun commit du canon ici.
```
Réparer uniquement les composants concernés ; si le texte change une scène, régénérer les images de cette scène. Revalider l'ensemble après correction. Retry réseau borné (1–2), timeout par appel et deadline globale. Pas de boucle infinie. La critique n'entraîne jamais l'envoi automatique ; à la limite, conserver la meilleure version sûre et ses anomalies. Si aucune version sûre, blocage explicite et demande de correction. Annulation coopérative et persistance de la progression. Ne pas relancer une tâche après crash sans action explicite.

### Score proposé

Scores 0 à 10 par critère, calcul du total dans le code : engagement 30 %, canon 25 %, visuel 20 %, lecture 15 %, choix 10 %. Seuil par défaut 85/100 ; max 3 itérations ; configurable. Contradiction confirmée -> canon = 0 et passage automatique interdit. Sécurité = condition bloquante indépendante du total ; images absentes ou non contrôlées = incomplet. Le score reste un proxy, pas une preuve d'envie de lire ni une validation pédagogique. Sélection : meilleures versions sûres et complètes d'abord, puis score ; anomalies bloquantes visibles et à résoudre avant validation finale (ou rejet humain).

### Profil de lecture (P1)

Conserver uniquement les mots des répliques enfant. Normalisation Unicode et segmentation française cohérente, définition explicite pour apostrophes, contractions et mots composés ; ne pas compter la ponctuation. `new_words = words_child - known_words`. Une liste initiale de mots fréquents adaptée au niveau évite de considérer tous les mots du chapitre 1 comme nouveaux. Réutiliser les nouveaux mots dans la suite. Exemples de limites configurables pour la démo : CP 2–4 nouveaux mots, répliques 6–8 mots ; retour trop dur baisse la limite et augmente la taille de police, trop facile ajuste en sens inverse, parfait conserve. Pas de diagnostic de niveau ni de mesure validée ; « mot déjà rencontré » ne signifie pas « mot acquis ». Contrôle déterministe et surlignage gestionnaire, pas sur la lettre sauf choix explicite. Calcul et commit du vocabulaire seulement après validation.

## 7. Interface et endpoints

UI adulte en français : liste des histoires, fiche héros, choix et feedback, ajout d'un dessin fictif, lancement, journal des étapes, scores et coûts, aperçu imprimable, comparaison des branches, validation/rejet. Afficher l'état réel et les erreurs, pas de fausse animation de génération. Démo de secours séparée et étiquetée.

API JSON :
- `GET /api/health` : backend, DB, modes disponibles sans secrets.
- `GET /api/stories`, `POST /api/stories`, `GET /api/stories/{id}`, `GET /api/stories/{id}/canon`.
- `POST /api/stories/{id}/fork` : depuis état validé.
- `POST /api/stories/{id}/creations` : multipart, photo + nom/idée, validation de la proposition.
- `POST /api/stories/{id}/runs` : choice, feedback, max_iterations, threshold ; retourne 202 + run_id.
- `GET /api/runs/{id}` : statut, étape, durée, progression ; `GET /api/runs/{id}/iterations`.
- `GET /api/runs/{id}/events` (SSE en bonus) ; polling toutes les 1–2 s suffit pour P0.
- `POST /api/runs/{id}/cancel`.
- `POST /api/runs/{id}/approve` : iteration_id, expected_revision ; transaction d'archivage.
- `POST /api/runs/{id}/reject` : commentaire ; nouveau run si demandé.
- `GET /api/chapters/{id}/print` ou page d'impression React ; CSS @page A4, sauts propres, 2–3 pages, typographie enfant distincte.
- `POST /api/demo/verify-sabotage` : test isolé, jamais mutation du canon ; accessible seulement en mode démo local.

Le frontend utilise une API typée, URL relative via proxy. Statuts : à générer, en génération, à relire, à envoyer, en attente du choix, à relancer, en pause, terminée. Job : queued, running, needs_review, approved, rejected, failed, cancelled, interrupted.

## 8. Fournisseurs et abonnements

Découpler les providers de l'orchestrateur :
- `TextProvider.generate_structured(...) -> result + usage`
- `VisionProvider.analyze(...) -> result + usage`
- `ImageProvider.generate(scene, references, ...) -> asset + usage`
- Implémenter d'abord Gemini API pour images avec références et un fournisseur texte (Gemini, OpenAI ou Anthropic selon clé disponible). Les modèles exacts sont des variables d'environnement ; vérifier leur disponibilité. Ollama pour texte local, vision seulement si modèle installé compatible ; pas de génération d'images supposée.
- `DemoProvider` : fixtures, illustrations synthétiques locales identifiées, coûts simulés = null. Ne jamais basculer silencieusement en demo en cas d'erreur API.
- Les abonnements ChatGPT et les API ont une facturation distincte. Codex offre officiellement des interfaces non interactives (`codex exec`, SDK), mais cela ne garantit pas que votre application narrative puisse consommer les quotas de votre abonnement. Vérifier les conditions du compte et de l'usage avant toute intégration.
- Gemini CLI accepte une connexion officielle Google et un mode headless, avec quotas selon compte. Ne pas réutiliser ses tokens OAuth hors CLI ; ne pas supposer que le CLI donne accès à l'API image. Pour votre application, API explicite par défaut.
- Claude Code permet l'usage natif avec abonnement. Anthropic précise que les applications tierces et les usages au nom d'utilisateurs doivent respecter ses conditions commerciales et d'authentification ; ne pas réutiliser un token de session ni proxyfier un abonnement. Utiliser API ou fournisseur cloud pris en charge.
- Une expérience CLI personnelle autorisée peut servir au développement ou à préparer des fixtures, mais ne pas en faire une dépendance du MVP. Aucun scraping de chat web, aucune extraction de cookies ou de credentials, aucun partage de comptes.
- Ollama : coût marginal d'appel API nul, mais coût machine/électricité et qualité non garantis. Par exemple tester un modèle Mistral déjà installé avec sorties JSON avant de l'utiliser sur une vraie histoire.

Sources officielles consultées le 12/12/2026 :
- OpenAI facturation : https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform
- Codex interfaces : https://developers.openai.com/blog/codex-as-a-platform
- Claude Code conditions : https://code.claude.com/docs/en/legal-and-compliance
- Gemini CLI : https://geminicli.com/docs/get-started/authentication/ et https://geminicli.com/docs/cli/headless/
- Gemini CLI conditions : https://geminicli.com/docs/resources/faq/
- Gemini API tarifs : https://ai.google.dev/gemini-api/docs/pricing/

### Configuration et coûts

```dotenv
APP_ENV=development
DATABASE_URL=sqlite:///./data/app.db
# Supabase : URL PostgreSQL du projet, TLS selon configuration.
STORAGE_BACKEND=local
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
SUPABASE_BUCKET=story-assets
TEXT_PROVIDER=demo
VISION_PROVIDER=demo
IMAGE_PROVIDER=demo
TEXT_MODEL=
VISION_MODEL=
IMAGE_MODEL=
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GEMINI_API_KEY=
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=
MAX_ITERATIONS=3
SCORE_THRESHOLD=85
RUN_TIMEOUT_SECONDS=300
MAX_CONCURRENT_RUNS=1
MAX_COST_EUR_PER_RUN=1.00
PRICE_CONFIG_PATH=./config/prices.json
USD_TO_EUR=
```
Le fichier `.env` réel n'est jamais commité. En vrai mode, valider les clés et modèles au démarrage ou avant run. Prix versionnés par modèle et unité (million de tokens, image/résolution, etc.), taux FX configuré et daté ; pas de prix supposé. Coût estimé = usage retourné × tarif applicable, par appel et cumulé ; afficher « inconnu » si métrique ou tarif absent. Mode local : coût API = 0, coût machine non compté. Si budget strict activé et coût inconnu, bloquer ou demander confirmation explicite ; ne pas garantir un plafond au centime près pour les appels externes en cours. Estimation préalable et limite d'appels. Ne pas confondre prix par image et prix par chapitre.

## 9. Démarrage local et collaboration

Prérequis : Python 3.11+, Node 22+ (ou version LTS compatible), Git. Installer dépendances backend/frontend. Documenter les commandes réellement testées.

Exemple de cible `make dev` ou `./scripts/dev.sh` : lance Uvicorn et Vite, trap pour arrêter les deux, chemins absolus, un seul environnement `.env` chargé côté serveur. Un lancement en deux terminaux doit rester possible. `make seed` initialise les fiches fictives du brief (Léo, Inès, Sacha, Nina), sans écraser une base existante. `make test` exécute pytest et vérification frontend. `make build` compile le frontend uniquement. `make serve` sert le build avec FastAPI. Sur Windows, documenter les équivalents manuels.

Git : branches `feature/backend-canon`, `feature/agents`, `feature/images`, `feature/frontend` ; contrats Pydantic/API et migrations définis avant développement parallèle. Pas de changements destructifs sur Supabase partagé. Une seule personne intègre les migrations. Secrets locaux par poste, pas dans Git ni dans les logs.

## 10. Tests / critères d'acceptation

1. Seed Léo chapitre 4 : couronne disparue, trappe, Moustache chat, feedback trop dur.
2. Générer deux branches indépendantes : descendre / prévenir la reine. Choix effectivement suivi ; canon source inchangé.
3. Vérifier deux illustrations où Léo conserve ses lunettes rondes rouges et cheveux bouclés ; référence réellement envoyée au modèle.
4. Injecter « Moustache aboie » dans un brouillon ; diagnostic sourcé et correction, pas d'écriture canonique.
5. Montrer historique des scores, coût/durée, appels et itérations. Le mode demo doit être signalé, aucune métrique simulée présentée comme constatée.
6. Valider une version ; archivage transactionnel puis recharger après redémarrage. Vérifier faits et sources.
7. Forcer refus API, timeout, JSON invalide, limite d'itérations ; UI reste exploitable, aucune perte du canon.
8. Tests unitaires pour score, blocage safety, segmentation mots, idempotence, isolation de branche, FK, rollback.
9. P1 : ajout d'un dessin fictif, référence visuelle conservée, création intégrée au récit et mémoire ; tester un vrai modèle si clé disponible.
10. Vérifier impression A4, lisibilité, absence de secrets et d'images/données d'enfants réels.

## 11. Démo de quatre minutes

0:00–0:25 : montrer lettre et problème ; l'enfant lit sur papier.  
0:25–1:15 : lancer une vraie génération (si durée réaliste), montrer deux branches prêtes et le choix qui change le récit.  
1:15–2:10 : visualiser les itérations, preuve du canon et cohérence des illustrations ; si possible montrer dessin original et réinterprétation.  
2:10–3:10 : sabotage isolé, correction, validation, faits qui se remplissent.  
3:10–4:00 : coût mesuré, architecture, lettre imprimée, conclusion.  
Préparer deux résultats réels à l'avance si l'API est lente ; distinguer explicitement replay et exécution live. Ne pas annoncer une amélioration mesurée de la lecture sans étude.

## 12. Sécurité et limites

Données exclusivement fictives ; fichiers du parent simulés par l'équipe. Taille d'upload limitée, chemins sécurisés, MIME validé, métadonnées retirées ; accès local, CORS limité ; secrets backend uniquement. Pas de données personnelles d'enfants, pas de partage public. Le contenu doit rester adapté aux 6–12 ans, avec validation humaine. Documenter modèles, bibliothèques, polices, illustrations et leurs licences dans THIRD_PARTY.md ; code original MIT selon cadre de participation, pas de licence inventée pour les modèles ou assets tiers.

Décisions ajoutées pour rendre le projet exécutable : FastAPI/Vite/SQLAlchemy, SQLite en secours, polling d'abord, quatre rôles + archiviste, score et limites par défaut, approbation transactionnelle. Le document est une spécification, pas un dépôt déjà développé/testé.
