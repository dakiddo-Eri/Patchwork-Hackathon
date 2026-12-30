create extension if not exists pgcrypto;

create table if not exists public.projects (
    id uuid primary key default gen_random_uuid(),
    submitted_by_sub text not null,
    submitted_by_email text not null,
    title text not null,
    city text not null,
    requirement text not null,
    description text not null,
    hours text not null default '',
    demo_url text,
    repo_url text not null,
    screenshot_url text not null,
    screenshot_path text not null,
    status text not null default 'pending'
        check (status in ('pending', 'approved', 'rejected')),
    review_note text not null default '',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

alter table public.projects
    add column if not exists review_note text not null default '';

create index if not exists projects_status_created_at_idx
    on public.projects (status, created_at desc);

create table if not exists public.reviewers (
    email text primary key,
    created_at timestamptz not null default now(),
    constraint reviewers_email_lowercase check (email = lower(email))
);

alter table public.projects enable row level security;
alter table public.reviewers enable row level security;
alter table public.projects add column if not exists hackatime_url text;

revoke all on public.projects from anon, authenticated;
revoke all on public.reviewers from anon, authenticated;
grant all on public.projects to service_role;
grant all on public.reviewers to service_role;

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
    'project-screenshots',
    'project-screenshots',
    true,
    2097152,
    array['image/png', 'image/jpeg', 'image/webp']
)
on conflict (id) do update
set public = excluded.public,
    file_size_limit = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;
