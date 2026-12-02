-- Counterbalance groups (docs/SCIENCE.md, "Counterbalance"; docs/DECISIONS.md, 2026-12-02): every new participant is assigned group A or B when the participant row is
-- made (the first login that holds a consent, so a refusal does not unbalance the groups) and keeps it: a returning Prolific ID gets the stored group. The groups play
-- value maps whose dominant feature alternates in opposite order (`ExperimentConfig.sessions` is A's list, `sessionsB` B's). New column at the end; a participant from before
-- this migration has none (null: they played the original maps; the game plays group A's list for a null group and the analysis treats them as a separate legacy set).

alter table public.participants add column study_group text check (study_group in ('A', 'B'));

-- The group with fewer participants so far, a random one when they are equal (block size 2: the counts never differ by more than one). The advisory lock makes two
-- simultaneous first logins take turns, so both cannot read the same counts.
create function server.assign_group() returns text
language plpgsql as $$
declare
    n_a integer;
    n_b integer;
begin
    perform pg_advisory_xact_lock(hashtextextended('study_group', 0));
    select count(*) filter (where study_group = 'A'), count(*) filter (where study_group = 'B') into n_a, n_b from public.participants;
    return case when n_a < n_b then 'A' when n_b < n_a then 'B' when random() < 0.5 then 'A' else 'B' end;
end $$;

-- The login assigns the group of a new participant and returns it (`study_group`, null for a legacy participant).
drop function server.start_participant(text, jsonb, text, text, jsonb, text, text);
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
                              'completion_code', (select e.completion_code from public.runs r join public.experiments e on e.code = r.experiment
                                                  where r.participant_id = pid and r.status = 'finished' and e.completion_code is not null
                                                  order by r.finished_at limit 1));
end $$;

revoke all on all functions in schema server from public, anon, authenticated;
