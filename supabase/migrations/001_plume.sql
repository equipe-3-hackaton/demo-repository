create schema if not exists plume;
set local search_path = plume, pg_catalog;
create table if not exists stories (
 id uuid primary key default gen_random_uuid(), hero text not null, universe text not null,
 theme text not null, profile jsonb not null, current_chapter int not null check(current_chapter between 0 and 12),
 revision int not null default 0, parent_id uuid references stories(id),
 base_revision int, created_at timestamptz not null default clock_timestamp()
);
create table if not exists generation_runs (
 id uuid primary key default gen_random_uuid(), story_id uuid not null references stories(id),
 base_revision int not null, number int not null, request jsonb not null, snapshot jsonb not null,
 status text not null check(status in ('queued','running','needs_review','approved','rejected','cancelled','failed','interrupted')),
 stage text not null, attempt int default 0, selected_id uuid, error text,
 started_at timestamptz not null default clock_timestamp(), ended_at timestamptz,
 unique(story_id,id)
);
create unique index if not exists one_active on generation_runs(story_id) where status in ('running','queued');
create table if not exists iterations (
 id uuid primary key default gen_random_uuid(), run_id uuid not null references generation_runs(id),
 number int not null, plan jsonb not null, draft jsonb not null, assets jsonb not null,
 report jsonb not null, elapsed_ms int not null, unique(run_id,number), unique(run_id,id)
);
create table if not exists model_calls (
 id uuid primary key default gen_random_uuid(), run_id uuid references generation_runs(id),
 attempt int not null, stage text not null, provider text not null, model text,
 billing_mode text not null, status text not null, duration_ms int not null,
 usage jsonb not null, estimated_eur double precision, equivalent_eur double precision,
 created_at timestamptz not null default clock_timestamp()
);
create table if not exists chapters (
 id uuid primary key default gen_random_uuid(), story_id uuid not null references stories(id),
 number int not null, run_id uuid unique, iteration_id uuid, draft jsonb not null, assets jsonb not null, score real,
 approved_at timestamptz not null default clock_timestamp(),
 unique(story_id,number), unique(story_id,id),
 foreign key(story_id,run_id) references generation_runs(story_id,id),
 foreign key(run_id,iteration_id) references iterations(run_id,id)
);
create table if not exists characters (
 id uuid primary key default gen_random_uuid(), story_id uuid not null references stories(id),
 name text not null, role text not null, traits text not null, ref text not null, unique(story_id,id)
);
create table if not exists facts (
 id uuid primary key default gen_random_uuid(), story_id uuid not null references stories(id),
 subject text not null, statement text not null, source_chapter_id uuid not null, active boolean not null default true,
 foreign key(story_id,source_chapter_id) references chapters(story_id,id)
);
create table if not exists relationships (
 story_id uuid not null, a uuid not null, b uuid not null, state text not null, chapter int not null,
 primary key(story_id,a,b), foreign key(story_id,a) references characters(story_id,id),
 foreign key(story_id,b) references characters(story_id,id), check(a<>b)
);
create table if not exists threads (
 id uuid primary key default gen_random_uuid(), story_id uuid not null references stories(id),
 description text not null, due int not null, closed boolean not null default false
);
create table if not exists world_elements (
 id uuid primary key default gen_random_uuid(), story_id uuid not null references stories(id),
 name text not null, description text not null, ref text not null, confirmed boolean not null default false,
 introduced int
);
create table if not exists vocab_seen (
 story_id uuid not null references stories(id), word text not null, first_chapter int not null,
 times_seen int not null, primary key(story_id,word)
);
