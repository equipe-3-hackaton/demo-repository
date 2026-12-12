create table if not exists stories (
 id text primary key not null, hero text not null, universe text not null,
 theme text not null, profile json not null, current_chapter int not null check(current_chapter between 0 and 12),
 revision int not null default 0, parent_id text references stories(id),
 base_revision int, created_at text not null default (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
create table if not exists generation_runs (
 id text primary key not null, story_id text not null references stories(id),
 base_revision int not null, number int not null, request json not null, snapshot json not null,
 status text not null check(status in ('queued','running','needs_review','approved','rejected','cancelled','failed','interrupted')),
 stage text not null, attempt int default 0, selected_id text, error text,
 started_at text not null default (strftime('%Y-%m-%dT%H:%M:%fZ','now')), ended_at text,
 unique(story_id,id)
);
create unique index if not exists one_active on generation_runs(story_id) where status in ('running','queued');
create table if not exists iterations (
 id text primary key not null, run_id text not null references generation_runs(id),
 number int not null, plan json not null, draft json not null, assets json not null,
 report json not null, elapsed_ms int not null, unique(run_id,number), unique(run_id,id)
);
create table if not exists model_calls (
 id text primary key not null, run_id text references generation_runs(id),
 attempt int not null, stage text not null, provider text not null, model text,
 billing_mode text not null, status text not null, duration_ms int not null,
 usage json not null, estimated_eur double precision, equivalent_eur double precision,
 created_at text not null default (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
create table if not exists chapters (
 id text primary key not null, story_id text not null references stories(id),
 number int not null, run_id text unique, iteration_id text, draft json not null, assets json not null, score real,
 approved_at text not null default (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
 unique(story_id,number), unique(story_id,id),
 foreign key(story_id,run_id) references generation_runs(story_id,id),
 foreign key(run_id,iteration_id) references iterations(run_id,id)
);
create table if not exists characters (
 id text primary key not null, story_id text not null references stories(id),
 name text not null, role text not null, traits text not null, ref text not null, unique(story_id,id)
);
create table if not exists facts (
 id text primary key not null, story_id text not null references stories(id),
 subject text not null, statement text not null, source_chapter_id text not null, active boolean not null default true,
 foreign key(story_id,source_chapter_id) references chapters(story_id,id)
);
create table if not exists relationships (
 story_id text not null, a text not null, b text not null, state text not null, chapter int not null,
 primary key(story_id,a,b), foreign key(story_id,a) references characters(story_id,id),
 foreign key(story_id,b) references characters(story_id,id), check(a<>b)
);
create table if not exists threads (
 id text primary key not null, story_id text not null references stories(id),
 description text not null, due int not null, closed boolean not null default false
);
create table if not exists world_elements (
 id text primary key not null, story_id text not null references stories(id),
 name text not null, description text not null, ref text not null, confirmed boolean not null default false,
 introduced int
);
create table if not exists vocab_seen (
 story_id text not null references stories(id), word text not null, first_chapter int not null,
 times_seen int not null, primary key(story_id,word)
);
