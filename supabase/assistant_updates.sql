-- Private connector entry point. The web application uses its existing owner-scoped sync.
create table if not exists coach_hq_internal.assistant_changes (
  owner_id uuid not null,
  request_id uuid not null,
  team_id text not null,
  operation text not null,
  arguments jsonb not null,
  before_revision bigint not null,
  after_revision bigint not null,
  primary key (owner_id, request_id)
);
revoke all on coach_hq_internal.assistant_changes from public, anon, authenticated;
alter table coach_hq_internal.assistant_changes enable row level security;

create or replace function coach_hq_internal.coaching_update(
  owner uuid, team text, expected bigint, request uuid, operation text, arguments jsonb
) returns bigint language plpgsql security invoker set search_path='' as $$
declare
  snapshot public.coach_hq_snapshots%rowtype;
  prior coach_hq_internal.assistant_changes%rowtype;
  team_index integer;
  item_index integer;
  path text[];
  previous jsonb;
  entry jsonb;
  note text := trim(arguments->>'text');
  next_revision bigint;
begin
  if request is null or jsonb_typeof(arguments) is distinct from 'object' then
    raise exception 'A request UUID and an arguments object are required';
  end if;
  select * into strict snapshot from public.coach_hq_snapshots where user_id=owner for update;
  select * into prior from coach_hq_internal.assistant_changes where owner_id=owner and request_id=request;
  if found then
    if (prior.team_id,prior.operation,prior.arguments) is distinct from (team,operation,arguments) then
      raise exception 'Request ID already used for a different change';
    end if;
    return prior.after_revision;
  end if;
  if snapshot.revision is distinct from expected then raise exception 'CLOUD_REVISION_CONFLICT'; end if;
  select ord-1 into strict team_index from jsonb_array_elements(snapshot.payload->'teams') with ordinality as teams(val,ord)
    where val->>'id'=team and val->'coachHQ'->>'schemaVersion'='1';
  path := array['teams',team_index::text,'coachHQ'];
  if operation in ('add_note','add_scout_observation') then
    if note is null or length(note) not between 1 and 2000 then raise exception 'Invalid note'; end if;
    entry := jsonb_build_object('id',request,'source','ChatGPT','date',(now() at time zone 'America/Los_Angeles')::date);
    if operation='add_note' then
      path := path || array['sharedNotes'];
      entry := entry || jsonb_build_object('text',note);
    else
      if arguments->>'confidence' is null or arguments->>'confidence' not in ('Preliminary','Confirmed','Recommendation') then
        raise exception 'Specify scouting confidence';
      end if;
      select ord-1 into strict item_index from jsonb_array_elements(snapshot.payload #> (path || array['scouting'])) with ordinality as scouts(val,ord)
        where lower(val->>'opponent')=lower(arguments->>'opponent');
      path := path || array['scouting',item_index::text,'logs'];
      entry := entry || jsonb_build_object('note',note,'source',arguments->>'confidence' || ' · ChatGPT');
    end if;
    previous := coalesce(snapshot.payload #> path,'[]'::jsonb);
    if jsonb_typeof(previous)<>'array' then raise exception 'Invalid existing record'; end if;
    snapshot.payload := jsonb_set(snapshot.payload,path,previous || jsonb_build_array(entry));
  elsif operation='review_play' then
    if arguments->>'mastery' is null or arguments->>'mastery' not in ('Not assessed','Introduced','Walkthrough','Live practice','Game-ready') then
      raise exception 'Invalid mastery';
    end if;
    select ord-1 into strict item_index from jsonb_array_elements(snapshot.payload #> (path || array['playbook'])) with ordinality as plays(val,ord)
      where val->>'id'=arguments->>'id';
    path := path || array['playbook',item_index::text];
    snapshot.payload := jsonb_set(snapshot.payload,path,(snapshot.payload #> path) || jsonb_build_object(
      'mastery',arguments->>'mastery','reviewSource','ChatGPT','reviewedOn',(now() at time zone 'America/Los_Angeles')::date));
  elsif operation='undo' then
    select * into strict prior from coach_hq_internal.assistant_changes
      where owner_id=owner and team_id=team and request_id=(coaching_update.arguments->>'request_id')::uuid and after_revision=expected and assistant_changes.operation<>'undo';
    select payload into strict previous from public.coach_hq_backups where user_id=owner and revision=prior.before_revision;
    snapshot.payload := previous;
  else raise exception 'Unknown operation';
  end if;
  next_revision := expected+1;
  insert into public.coach_hq_backups(user_id,revision,payload,saved_at)
    select user_id,revision,payload,updated_at from public.coach_hq_snapshots where user_id=owner
    on conflict(user_id,revision) do nothing;
  if not exists(select 1 from public.coach_hq_backups b join public.coach_hq_snapshots s using(user_id,revision)
      where s.user_id=owner and b.payload=s.payload) then raise exception 'Backup verification failed'; end if;
  update public.coach_hq_snapshots set payload=snapshot.payload,revision=next_revision,updated_at=now(),device_id='Coach HQ assistant'
    where user_id=owner and revision=expected;
  insert into public.coach_hq_backups(user_id,revision,payload,saved_at) values(owner,next_revision,snapshot.payload,now());
  insert into coach_hq_internal.assistant_changes values(owner,request,team,operation,arguments,expected,next_revision);
  return next_revision;
end $$;
revoke all on function coach_hq_internal.coaching_update(uuid,text,bigint,uuid,text,jsonb) from public, anon, authenticated;
