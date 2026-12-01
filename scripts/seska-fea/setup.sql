-- SESKA FEA app: private bucket + email access list.
-- Run once in the Supabase dashboard: SQL Editor > New query > paste > Run.
-- The emails themselves are added with `seska_fea_admin.py allow`, so they never live in this public repo.

-- 1. Access list. RLS on and no policies: browsers can neither read nor change it.
create table if not exists public.seska_fea_allowlist (
  email text primary key check (email = lower(email)),
  added_at timestamptz not null default now()
);
alter table public.seska_fea_allowlist enable row level security;

-- 2. "Is the signed-in, email-verified user on the list?" Used by storage policies and the page.
create or replace function public.seska_fea_allowed()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1
    from public.seska_fea_allowlist a
    where a.email = lower(coalesce(auth.jwt() ->> 'email', ''))
  );
$$;
revoke all on function public.seska_fea_allowed() from public, anon;
grant execute on function public.seska_fea_allowed() to authenticated;

-- 3. Private bucket for the captures and data.json.
insert into storage.buckets (id, name, public)
values ('seska-fea', 'seska-fea', false)
on conflict (id) do update set public = false;

-- 4. Only allowlisted users may read (and therefore sign URLs for) objects in the bucket.
--    No insert/update/delete policies: uploads go through the admin script with the secret key.
drop policy if exists "seska-fea: allowlisted read" on storage.objects;
create policy "seska-fea: allowlisted read"
on storage.objects
for select
to authenticated
using (bucket_id = 'seska-fea' and public.seska_fea_allowed());
