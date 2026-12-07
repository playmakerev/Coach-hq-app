create table coach_hq_internal.login_names (
 username text primary key check (username=lower(username)),
 owner_id uuid not null unique references auth.users(id)
);
revoke all on coach_hq_internal.login_names from public,anon,authenticated;
alter table coach_hq_internal.login_names enable row level security;

create function public.coach_hq_login_address(login_name text)
returns text language sql stable security definer set search_path='' as $$
 select u.email::text from coach_hq_internal.login_names n
 join auth.users u on u.id=n.owner_id
 where n.username=lower(trim(login_name)) and u.email_confirmed_at is not null
$$;
revoke all on function public.coach_hq_login_address(text) from public,anon,authenticated;
grant execute on function public.coach_hq_login_address(text) to service_role;
