# Plume · L’atelier de lettres illustrées

Backoffice local pour préparer une saison de douze lettres en français. Quatre héros entièrement fictifs. L’enfant lit, choisit et dessine sur papier. Le gestionnaire seul utilise le navigateur. Ne jamais transmettre de données ou de photos d’enfants réels.

## Démarrer sur le Mac du jury

Prévoir Python 3.11 ou 3.12 ou 3.13, Node 22.12+ avec npm, make et PostgreSQL 15+ avec initdb et pg_ctl dans le PATH. Testé sur ce Mac avec Python 3.13, Node 25 et Postgres.app 19. Si nécessaire avec Postgres.app, lancer `export PATH="/Applications/Postgres.app/Contents/Versions/latest/bin:$PATH"`.

```sh
make setup
make build
make jury
```

Ouvrir [Plume](http://127.0.0.1:8000). Ctrl+C arrête le serveur. La base persiste dans data/postgres, hors Git. Elle écoute uniquement sur un socket Unix privé. Pour l’arrêter après la démo, utiliser `PLUME_LOCAL_DB=true make stop`. Garder le dossier du projet au même emplacement et la même version majeure de PostgreSQL.

| Commande | Effet |
| --- | --- |
| `make jury` | PostgreSQL local obligatoire, seed idempotent, illustration et vision simulées, Antigravity réel pour le texte. Consomme le quota du propriétaire. |
| `make demo` | PostgreSQL local obligatoire, seed et simulation complète, sans requête IA ni Supabase. Idéal hors ligne après installation. |
| `make doctor` | Vérifie la configuration du .env. Pour le serveur actif, consulter [health](http://127.0.0.1:8000/health). Les deux modes ci-dessus imposent leurs propres valeurs. |
| `make seed` | Applique les migrations puis les quatre histoires à la base configurée. En l’absence d’URL SQL, démarre le cluster local. |
| `make dev` | Lance Vite sur 5173 et FastAPI sur 8000, selon .env, après le seed. |
| `make serve` | Sert frontend/dist et l’API avec un worker FastAPI, selon .env. |
| `make smoke` | Lance un brouillon de Léo avec les fournisseurs configurés. Exécuter serveur arrêté. Peut consommer un quota ou facturer des appels. |
| `make test` | Pytest sur un schéma local neuf, typecheck TypeScript et tests Node. |
| `make e2e` | Build et Chrome installé, serveur de test 8132. Vérifie les deux branches, les preuves, le PDF et l’archivage. Captures et PDF sous data/. |

Les tests utilisent des schémas locaux dédiés, conservés pour inspection. Sur un nouveau Mac, les exemples sont recréés. Les brouillons et PDF locaux du poste de préparation ne font pas partie des seeds. Les commandes npm racine build, dev, start et test sont des alias. L’ancien exemple GitHub reste séparé à la racine.

## Démo de quatre minutes

1. **0:00–0:25** Ouvrir la dernière génération réussie de Léo et montrer les deux voix et la place pour dessiner. Indiquer les fournisseurs employés. Les images du mode jury sont fixes.
2. **0:25–1:15** Sur la fiche de Léo, comparer la trappe et la reine. Préparer les branches avant le passage si le CLI est lent. En simulation la comparaison prend quelques secondes. Une comparaison crée deux histoires indépendantes.
3. **1:15–2:10** Ouvrir une branche. Basculer entre les versions. En simulation Léo, le test spécialisé « Moustache aboie » cite un fait du chapitre 1, puis la correction rétablit « miaule ». La vérification de provenance n’est pas une garantie sémantique générale.
4. **2:10–3:10** Comparer le dessin fictif confirmé avec le récit. Dans la simulation il apparaît en médaillon. Valider uniquement une version sûre. Montrer les faits, le vocabulaire et la révision sur la branche.
5. **3:10–4:00** Montrer le journal, les coûts et le PDF A4 via Imprimer. Désactiver les en-têtes du navigateur. Les textes longs peuvent occuper plus de deux pages.

Le score sur 100 pondère engagement 30 %, canon 25 %, visuel 20 %, lecture 15 % et choix 10 %. Sécurité, références et contradictions restent bloquantes. Ce score ne mesure pas un progrès pédagogique. Les répliques enfant seules alimentent le vocabulaire, en minuscules Unicode, avec coupure aux apostrophes et traits d’union. Le retour de lecture ajuste les plafonds et la police à la validation.

## Configuration privée

Le fichier .env racine n’est jamais remplacé. Les variables de processus priment. Voir [.env.example](.env.example) et [Supabase](supabase/README.md). Aucune clé Vite. Sans configuration IA, les trois modes valent demo. Le mode mixte est affiché dès qu’une partie du workflow est simulée. La validation exige le même fournisseur texte que le brouillon.

- Pour Antigravity, installer le [CLI officiel](https://antigravity.google/docs/install/), lancer `agy login` manuellement puis `agy --version`. Choisir `TEXT_PROVIDER=antigravity` ou l’alias AGENT_PROVIDER. TEXT_MODEL facultatif, sinon modèle par défaut du CLI. Chaque tâche lance [agy en mode headless](https://antigravity.google/docs/cli/headless/) avec schéma JSON dans un répertoire temporaire, environnement filtré, permissions restreintes et timeout. Pas de partage de compte. Le CLI testé n’a pas proposé generate_image dans cette session. La vision Antigravity sur fichiers est expérimentale.
- Pour Gemini, sélectionner explicitement `gemini` ou `gemini_api` sur les rôles voulus, renseigner GEMINI_API_KEY et les modèles correspondants TEXT_MODEL, IMAGE_MODEL, VISION_MODEL. Pour des images réelles, configurer IMAGE_PROVIDER et VISION_PROVIDER sur gemini ainsi que IMAGE_MAX_REFERENCES selon le [modèle compatible](https://ai.google.dev/gemini-api/docs/image-generation). Les références PNG sont envoyées au SDK. Aucun modèle ou prix n’est présumé. En mode Supabase les fichiers sont privés, en local sous data/assets.
- Le secours textuel Antigravity vers Gemini exige ALLOW_PAID_FALLBACK=true, GEMINI_FALLBACK_MODEL et GEMINI_API_KEY. Un choix direct de Gemini peut être payant. Les modes jury et demo désactivent le secours. Le coût marginal de l’abonnement reste inconnu. Pour une estimation, ajouter dans config/prices.json une entrée par nom de modèle, avec date ISO, input_eur et output_eur par million de tokens ou per_image_eur par image selon les [tarifs](https://ai.google.dev/gemini-api/docs/pricing/). Convertir en euros au taux du jour documenté dans l’entrée. Un usage inconnu ou un cache non tarifé reste inconnu. MAX_COST_EUR_PER_RUN contrôle le cumul avant l’appel suivant, sans garantie de plafond sur les requêtes engagées.
- Ollama texte facultatif sur 127.0.0.1:11434. Vérifier `ollama list`, choisir TEXT_PROVIDER=ollama et TEXT_MODEL déjà disponible. Pas de téléchargement automatique. Aucun adaptateur Claude ou OpenAI. Les abonnements et la facturation API sont distincts, voir [OpenAI](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform) et [Anthropic](https://code.claude.com/docs/en/legal-and-compliance).

## Développement

macOS ou Linux, depuis la racine, après setup et seed. Terminal 1 avec `PYTHONPATH=backend .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`. Terminal 2 avec `npm --prefix frontend run dev`. API documentée sur [Swagger](http://127.0.0.1:8000/docs). Un seul serveur par base. Au démarrage, les générations orphelines passent en interruption sans reprise automatique.

Sous Windows, utiliser WSL pour la démo locale. En PowerShell natif avec la base Supabase configurée, lancer

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend/requirements.txt -c backend/requirements.lock
npm --prefix frontend ci
$env:PYTHONPATH = "backend"
.venv\Scripts\python.exe -m app.cli seed
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Dans un autre terminal, lancer `npm --prefix frontend run dev` ou `npm --prefix frontend run build`.

## État de vérification

Testé localement sur macOS avec PostgreSQL, Chrome et Antigravity 1.5.30. Le chapitre « Le passage secret sous la tour » a atteint la relecture en deux versions avec une note visuelle simulée. La validation transactionnelle est testée en mode démo. Les appels payants Gemini, la vision réelle, les écritures distantes Supabase, Ollama et Windows n’ont pas été validés en conditions réelles. Les personnages sont limités aux fiches du scénario. Les dessins enrichissent les objets. Les trames complètes, le cache interhistoires et la vidéo restent hors MVP. Voir [ressources et licences](THIRD_PARTY.md).

---

# Welcome to your organization's demo respository
This code repository (or "repo") is designed to demonstrate the best GitHub has to offer with the least amount of noise.

The repo includes an `index.html` file (so it can render a web page), two GitHub Actions workflows, and a CSS stylesheet dependency.
daylami.affane03@gmail.com 