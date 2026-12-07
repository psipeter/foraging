-- The completion code belongs to the first experiment (the tutorial, 2026-12-04: it pays the fixed amount Prolific approves), and a development build with no code registered
-- (`experiments.completion_code` null) gives the dummy code at the end of the run and now in the menu too: the menu's "Submit code" step is shown, and the studies stay closed until the
-- participant presses Continue, as with a real code. Before, the menu's `completion_code` was null for an experiment without a registered code, so a development build skipped the step.
-- The carrier is the first experiment (by menu order) that a build offers and that has a code registered, else the first one that a build offers.

create function server.code_carrier() returns text
language sql stable as $$
    with listed as (select e.code, e.sort_order, e.completion_code from public.experiments e
                    where exists (select 1 from public.release_experiments re where re.experiment = e.code))          -- an experiment some build offers (not the legacy one)
    select coalesce((select code from listed where completion_code is not null order by sort_order, code limit 1),
                    (select code from listed order by sort_order, code limit 1));
$$;

-- "I have submitted my code" (the menu's Continue): allowed once the run of the carrier is finished. Idempotent.
create or replace function server.confirm_code(p_participant uuid, p_token_hash text) returns jsonb
language plpgsql as $$
declare
    stamp timestamptz;
begin
    perform server.check_participant(p_participant, p_token_hash);
    if not exists (select 1 from public.runs r where r.participant_id = p_participant and r.status = 'finished' and r.experiment = server.code_carrier()) then
        raise exception 'no_code_yet' using errcode = 'P0001';
    end if;
    update public.participants set code_confirmed_at = coalesce(code_confirmed_at, now()) where participant_id = p_participant
        returning code_confirmed_at into stamp;
    return jsonb_build_object('code_confirmed_at', stamp);
end $$;

-- The login returns the carrier's code (the dummy when none is registered) once the participant finished that experiment.
create or replace function server.start_participant(p_token_hash text, p_build jsonb, p_pid text, p_version text, p_consent jsonb default null,
                                         p_study text default null, p_session text default null)
returns jsonb
language plpgsql as $$
declare
    commit text := p_build ->> 'commit';
    pid uuid;
    p public.participants;
begin
    if commit is null or not exists (select 1 from public.releases where build_commit = commit) then
        raise exception 'unknown_build' using errcode = 'P0001';
    end if;
    if p_pid is not null then
        perform pg_advisory_xact_lock(hashtextextended('pid:' || p_pid, 0));
        select participant_id into pid from public.pid_registry where prolific_pid = p_pid;
    end if;
    if p_version is not null and p_consent is null
       and (pid is null or not exists (select 1 from public.consents where participant_id = pid and version = p_version)) then
        return jsonb_build_object('needs_consent', true);
    end if;
    if pid is null then
        insert into public.participants (token_hash, study_id, session_id, study_group) values (p_token_hash, p_study, p_session, server.assign_group()) returning participant_id into pid;
        if p_pid is not null then
            insert into public.pid_registry (prolific_pid, participant_id) values (p_pid, pid);
        end if;
    else
        perform pg_advisory_xact_lock(hashtextextended('participant:' || pid::text, 0));
        update public.participants set token_hash = p_token_hash, study_id = coalesce(p_study, study_id), session_id = coalesce(p_session, session_id)
            where participant_id = pid;
    end if;
    if p_consent is not null and not exists (select 1 from public.consents where participant_id = pid and version = p_consent ->> 'version') then
        insert into public.consents (participant_id, version, signature, client_time)
            values (pid, p_consent ->> 'version', p_consent ->> 'signature', (p_consent ->> 'at')::timestamptz);
    end if;
    select * into p from public.participants where participant_id = pid;
    return jsonb_build_object('needs_consent', false, 'participant_id', pid, 'experiments', server.menu(pid, commit),
                              'code_confirmed_at', p.code_confirmed_at, 'cashed_out_at', p.cashed_out_at, 'study_group', p.study_group,
                              'completion_code', (select coalesce(e.completion_code, 'DUMMY-COMPLETION-CODE') from public.runs r join public.experiments e on e.code = r.experiment
                                                  where r.participant_id = pid and r.status = 'finished' and e.code = server.code_carrier()));
end $$;

revoke all on all functions in schema server from public, anon, authenticated;
