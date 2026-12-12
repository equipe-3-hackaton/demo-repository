# Base de l’atelier

Plume utilise le même SQL PostgreSQL en local et sur le projet Supabase existant. Les bases sont séparées. Il n’y a aucune synchronisation automatique. `make jury` et `make demo` imposent le stockage local.

Pour le projet existant, renseigner dans le fichier .env racine, sans les commiter, les variables suivantes.

- `DATABASE_URL` contient l’URL PostgreSQL directe ou le pooler de session, avec mot de passe encodé et TLS configuré, par exemple `?sslmode=require`. La clé publiable REST ne permet pas de lancer la migration.
- `SUPABASE_URL` ou `NEXT_PUBLIC_SUPABASE_URL` désigne la racine HTTPS du projet. `SUPABASE_SERVICE_ROLE_KEY` reste dans FastAPI pour Storage.
- `SUPABASE_BUCKET=story-assets`. La deuxième migration crée ce bucket privé en l’absence d’un bucket de ce nom. Pour un bucket différent ou préexistant, vérifier manuellement son caractère privé, PNG et plafond de 12 Mo. Les règles existantes restent intactes.
- Laisser `PLUME_LOCAL_DB=false`. Arrêter le serveur avant de changer de base.

Exécuter `make doctor`, puis `make seed` avec le rôle autorisé à créer le schéma et le bucket, puis `make doctor` et `make serve`. Le premier diagnostic signale un schéma absent avant l’initialisation. Sans accès SQL, le diagnostic REST facultatif lit la description OpenAPI ou les statuts HTTP de quatre tables publiques. Une réponse 404 ne prouve pas l’absence d’une table privée.

Les scripts de migrations s’exécutent en une transaction dans l’ordre des noms. Le code liste les tables du schéma cible avant migration. Les scripts sont additifs et ne modifient pas les tables publiques du projet. Ne pas exposer le schéma plume dans la Data API. Les exemples de seeds sont importés par Python depuis seeds/stories.json, sans réinitialiser une histoire existante. Les chapitres fictifs intermédiaires ne sont pas tous reconstitués.

Pour une inspection manuelle en lecture seule depuis le SQL Editor du projet existant, utiliser

```sql
select table_schema,table_name from information_schema.tables
where table_schema in ('public','plume') order by 1,2;
select id,public from storage.buckets where id='story-assets';
```

Le contrôle de version verrouille la génération et l’histoire. L’étape de préparation de l’archive s’exécute hors transaction. La relecture sous verrou, la promotion des références immuables, le chapitre, les faits, les relations, les fils, le vocabulaire et la révision partagent le même commit. Le stockage de fichiers précède la validation, donc un rejet peut laisser des objets privés non référencés par un chapitre. Aucun nettoyage automatique.
