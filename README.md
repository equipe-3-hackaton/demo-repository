# Plume · L’atelier de lettres illustrées

## Lancement

Sur le Mac déjà équipé, lancer **`npm start`** depuis la racine puis ouvrir [Plume](http://127.0.0.1:8000). Ctrl+C arrête le serveur.

Pour une première installation, prévoir Python 3.11 à 3.13 avec SQLite 3.35 ou ultérieur, Node 22.12+ et Make, puis exécuter

```sh
make setup
npm start
```

Le démarrage compile le frontend, lance FastAPI et crée les tables sans ajouter d’histoire. Les données persistent dans `data/plume.sqlite3`, les dessins dans `data/assets/`. Ces deux emplacements sont privés et ignorés par Git. Arrêter Plume avant de les copier ensemble. Aucun service de base de données ni compte distant requis. Les anciennes variables de connexion et DEMO_MODE sont ignorées.

## Présenter une lettre

1. Ouvrir [Nouvelle histoire](http://127.0.0.1:8000/#/new). Renseigner un profil fictif, son niveau de lecture, ses passions et une longueur cible de 350, 500 ou 700 mots.
2. Choisir un univers, une qualité, une ambiance et une mission. À défaut de mission personnalisée, la suggestion de l’univers sera retenue.
3. Ajouter éventuellement le dessin d’une création fictive. Sélectionner ou déposer une image PNG, JPEG ou WebP de moins de 8 Mo, donner son nom et expliquer ce qu’elle permet de faire. Utiliser uniquement des dessins sans photo ni donnée personnelle d’enfant.
4. Créer la première lettre. Le scénariste, le rédacteur et le critique utilisent le modèle indiqué dans le journal dès le premier chapitre. Le dessin apparaît en médaillon sur la lettre. Les contrôles de citations, du vocabulaire et du nombre de mots s’exécutent en Python.
5. Relire, imprimer en A4 ou enregistrer en PDF. Seule la validation du gestionnaire ajoute le chapitre, les faits et les mots à la mémoire de l’histoire.
6. Sur la fiche, saisir le choix reçu sur papier, confirmer un nouveau dessin, indiquer la difficulté et créer le chapitre suivant. La comparaison produit des branches indépendantes.

## Génération

Le serveur vérifie le quota de l’abonnement avec `agy usage --json`. Utiliser le compte du propriétaire du poste avec `agy login`. Si le quota Gemini du CLI est épuisé ou si son solde hebdomadaire passe sous 5 %, Plume utilise le modèle local `ministral-3:8b` déjà installé via Ollama. Plume peut démarrer le service local au lancement. Aucun téléchargement automatique. Pour rester en local même après renouvellement, définir `TEXT_PROVIDER=ollama` et `TEXT_MODEL=ministral-3:8b`. Une erreur laisse une trace dans le journal. Les simulations sont réservées aux tests.

## Illustrations

Sans clé, Plume affiche les deux images de la galerie et exclut le visuel de la note. Pour générer deux scènes avec [Gemini](https://ai.google.dev/gemini-api/docs/image-generation), obtenir une clé de projet avec facturation dans [Google AI Studio](https://aistudio.google.com/apikey). Dans `.env`, utiliser `IMAGE_PROVIDER=gemini_api`, remplir `GEMINI_API_KEY` et redémarrer. Ne jamais partager la clé. Vérifier le modèle dans Configuration. Le modèle par défaut est `gemini-nano-banana-3` en 1K au format 3:2.

Les descriptions de scène, références et dessins confirmés sont transmis à Google. Les appels image et les corrections peuvent être facturés. Le critique examine les images avec le fournisseur de vision actif. Pour garder la critique sur ce Mac, définir `VISION_PROVIDER=ollama` et `VISION_MODEL=ministral-3:8b`. Pour désactiver les images distantes, choisir `IMAGE_PROVIDER=gallery`. Le secours payant du texte est indépendant et désactivé par défaut. Sans tarif ou consommation exploitable, le coût reste inconnu.

## Développement

`make dev` démarre Vite sur 5173 et FastAPI sur 8000. `make doctor` et [health](http://127.0.0.1:8000/health) indiquent la disponibilité de SQLite et des fournisseurs. `make test` lance les tests isolés, TypeScript et les tests Node. `make e2e` nécessite Chrome et vérifie le parcours complet sur une base SQLite temporaire. Les tests ne consomment aucun quota. `make smoke` utilise le fournisseur configuré et peut entraîner une consommation réelle. Ne pas exécuter plusieurs serveurs sur le même fichier SQLite.

Le schéma est dans [schema.sql](backend/app/repositories/schema.sql). Les quatre exemples se trouvent dans [stories.json](backend/fixtures/stories.json). Les documents de cadrage initiaux décrivent des variantes historiques. Le présent guide décrit l’application active. Voir [ressources et licences](THIRD_PARTY.md).
