-- Prolific pipeline (docs/DECISIONS.md, "Prolific: one shared code, the bonus at cash out"): a participant finishes the tutorial and the first study, enters the
-- shared completion code on Prolific and presses Continue in the menu (`code_confirmed_at`), may play the other studies, and presses Cash out (`cashed_out_at`),
-- which asks for the bonus (paid by hand) and closes the participant: no run is started or resumed afterwards. The Prolific study and session ids are kept from
-- the page address (the session id is what Prolific's bonus form calls the submission id; checked on the first real submission). New columns at the end.

alter table public.participants add column code_confirmed_at timestamptz;
alter table public.participants add column cashed_out_at     timestamptz;
alter table public.participants add column study_id          text;
alter table public.participants add column session_id        text;

-- The login keeps the Prolific study and session ids of the page address and returns the two stamps and the shared completion code once a study that carries
-- one is finished (null before: the menu shows the code from then on).
drop function server.start_participant(text, jsonb, text, text, jsonb);
create function server.start_participant(p_token_hash text, p_build jsonb, p_pid text, p_version text, p_consent jsonb default null,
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
        insert into public.participants (token_hash, study_id, session_id) values (p_token_hash, p_study, p_session) returning participant_id into pid;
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
                              'code_confirmed_at', p.code_confirmed_at, 'cashed_out_at', p.cashed_out_at,
                              'completion_code', (select e.completion_code from public.runs r join public.experiments e on e.code = r.experiment
                                                  where r.participant_id = pid and r.status = 'finished' and e.completion_code is not null
                                                  order by r.finished_at limit 1));
end $$;

-- A new or unfinished run is refused after a cash-out (a finished run still answers with its status, points and code, so the menu can show it).
drop function server.start_run(text, uuid, text, text, jsonb, integer);
create function server.start_run(p_run_token_hash text, p_participant uuid, p_participant_token_hash text, p_experiment text, p_build jsonb, p_expected integer default null)
returns jsonb
language plpgsql as $$
declare
    commit text := p_build ->> 'commit';
    r public.runs;
    e public.experiments;
    rid uuid;
    n integer;
begin
    perform server.check_participant(p_participant, p_participant_token_hash);
    if commit is null or not exists (select 1 from public.releases where build_commit = commit) then
        raise exception 'unknown_build' using errcode = 'P0001';
    end if;
    select ex.* into e from public.experiments ex
        join public.release_experiments re on re.experiment = ex.code and re.build_commit = commit where ex.code = p_experiment;
    if not found then
        raise exception 'unknown_experiment' using errcode = 'P0001';
    end if;
    if p_expected is not null then
        select re.n_sessions into n from public.release_experiments re where re.build_commit = commit and re.experiment = p_experiment;
        if not (select development from public.releases where build_commit = commit) then
            raise exception 'reduced_run_not_allowed' using errcode = 'P0001';
        end if;
        if p_expected < 1 or p_expected > n then
            raise exception 'reduced_run_not_allowed' using errcode = 'P0001';
        end if;
    end if;
    select run_id into rid from public.runs where participant_id = p_participant and experiment = p_experiment;
    if found then
        perform pg_advisory_xact_lock(hashtextextended(rid::text, 0));
        select * into r from public.runs where run_id = rid for update;
        if r.status <> 'in_progress' then
            return jsonb_build_object('run_id', r.run_id, 'status', r.status, 'experiment', p_experiment,
                                      'completion_code', case when r.status = 'finished' then coalesce(e.completion_code, 'DUMMY-COMPLETION-CODE') end);
        end if;
        if exists (select 1 from public.participants where participant_id = p_participant and cashed_out_at is not null) then
            raise exception 'cashed_out' using errcode = 'P0001';
        end if;
        update public.runs set token_hash = p_run_token_hash, expected_sessions = p_expected,
            build_commits = case when commit = any (build_commits) then build_commits else array_append(build_commits, commit) end
            where run_id = rid;
    else
        if exists (select 1 from public.participants where participant_id = p_participant and cashed_out_at is not null) then
            raise exception 'cashed_out' using errcode = 'P0001';
        end if;
        if exists (select 1 from unnest(e.requires) q
                   where not exists (select 1 from public.runs f where f.participant_id = p_participant and f.experiment = q and f.status = 'finished')) then
            raise exception 'prerequisite_unmet' using errcode = 'P0001';
        end if;
        insert into public.runs (token_hash, platform, build_commit, build_commits, build_dirty, unity_version, participant_id, experiment, expected_sessions)
            values (p_run_token_hash, p_build ->> 'platform', commit, array[commit], (p_build ->> 'dirty')::boolean, p_build ->> 'unity_version',
                    p_participant, p_experiment, p_expected)
            returning run_id into rid;
    end if;
    return jsonb_build_object('run_id', rid, 'status', 'in_progress', 'experiment', p_experiment, 'resume', server.resume_state(rid));
end $$;

-- "I have submitted my code" (the menu's Continue): allowed once a finished run of an experiment that carries a completion code exists. Idempotent.
create function server.confirm_code(p_participant uuid, p_token_hash text) returns jsonb
language plpgsql as $$
declare
    stamp timestamptz;
begin
    perform server.check_participant(p_participant, p_token_hash);
    if not exists (select 1 from public.runs r join public.experiments e on e.code = r.experiment
                   where r.participant_id = p_participant and r.status = 'finished' and e.completion_code is not null) then
        raise exception 'no_code_yet' using errcode = 'P0001';
    end if;
    update public.participants set code_confirmed_at = coalesce(code_confirmed_at, now()) where participant_id = p_participant
        returning code_confirmed_at into stamp;
    return jsonb_build_object('code_confirmed_at', stamp);
end $$;

-- Cash out: asks for the bonus and closes the participant (see server.start_run). Needs the code confirmed first. Idempotent.
create function server.cash_out(p_participant uuid, p_token_hash text) returns jsonb
language plpgsql as $$
declare
    stamp timestamptz;
begin
    perform server.check_participant(p_participant, p_token_hash);
    if not exists (select 1 from public.participants where participant_id = p_participant and code_confirmed_at is not null) then
        raise exception 'code_not_confirmed' using errcode = 'P0001';
    end if;
    update public.participants set cashed_out_at = coalesce(cashed_out_at, now()) where participant_id = p_participant
        returning cashed_out_at into stamp;
    return jsonb_build_object('cashed_out_at', stamp);
end $$;

revoke all on all functions in schema server from public, anon, authenticated;
