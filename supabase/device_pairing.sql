-- Applied to the existing Coach HQ project; no coaching records changed.
create table if not exists coach_hq_internal.device_pairs (
 code_hash bytea primary key,
 owner_id uuid not null references auth.users(id) on delete cascade,
 expires_at timestamptz not null,
 created_at timestamptz not null default now()
);
alter table coach_hq_internal.device_pairs enable row level security;
revoke all on coach_hq_internal.device_pairs from public,anon,authenticated;
create or replace function public.coach_hq_redeem_pair(p_code text) returns text
language plpgsql security definer set search_path='' as $$
declare who uuid; addr text;
begin
 if p_code is null or p_code !~ '^[0-9a-f]{64}$' then return null; end if;
 delete from coach_hq_internal.device_pairs
 where code_hash=pg_catalog.sha256(pg_catalog.convert_to(p_code,'UTF8')) and expires_at>pg_catalog.now()
 returning owner_id into who;
 if who is null then return null; end if;
 select u.email::text into addr from auth.users u
 join coach_hq_internal.scoreboard_source m on m.owner_id=u.id
 where u.id=who and u.email_confirmed_at is not null;
 return addr;
end $$;
revoke all on function public.coach_hq_redeem_pair(text) from public,anon,authenticated;
grant execute on function public.coach_hq_redeem_pair(text) to service_role;
