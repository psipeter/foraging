# docs/ONLINE_DATA_PLAN.md — online data collection: protocol and build plan

Rationale and rejected alternatives: `docs/DECISIONS.md` ("Online data collection"). Status: **phases 1 to 5 built (schema, codec, local layout, replay adaptation; server functions, reference client, admin and pull, end-to-end tests; the Unity recorder, sinks, uploader and pause gate; resume; the WebGL build); phase 6 not started.** Phase 2 is **deployed** to the Supabase project `emdgczidpqdhftzujyte` (2026-10-29) and passes `scripts/server_smoke.py` there; the world files of that day are registered, no release is (the first real one is registered with the first Unity build). Nothing
below changes task design, reward, visuals or session flow; it changes how a session is recorded, uploaded and resumed.

## 1. Data model (Postgres, separate Supabase project)

All tables are keyed by `run_id` (server-issued, pseudonymous). RLS enabled, no policies for `anon`/`authenticated`: only the
Edge Functions (service role) read or write.

| Table | One row per | Columns (sketch) |
|---|---|---|
| `runs` | participant run: one per (participant, experiment) | `run_id`, `participant_id`, `experiment`, `token_hash`, `platform`, `build_commit`, `build_dirty`, `unity_version`, `started_at`, `finished_at`, `status` |
| `participants` | person | `participant_id`, `token_hash` (the participant's bearer secret), `created_at` |
| `pid_registry` | participant | `prolific_pid`, `participant_id` (kept apart from analysis tables) |
| `experiments`, `release_experiments` | experiment / experiment offered by a build | `code`, `title`, `requires`, `sort_order`, `completion_code`, `payout`; `build_commit`, `experiment`, `n_sessions` |
| `consents` | signed consent (once per participant and consent version, at login) | `participant_id`, `version` (consent text), `signature` (typed name), `client_time`, `recorded_at` (kept apart from analysis tables) |
| `sessions` | session in a run | `run_id`, `session_index`, `name`, `world_sha256`, `config` jsonb (the full `SessionConfig`), `display` jsonb, `frame_stats`, `started_at`, `ended_at`, `completed`, `foraging_points` (the harvest points), `ranking_points` (the points its selection sets paid, 0 in a practice session; both written at the session's end, the total is their sum and is not stored) |
| `events` | event | `run_id`, `session_index`, `seq`, `t`, `real`, `type`, `tree_id`, `k`, `reward`, `running_total`, `payload` jsonb |
| `trajectory` | chunk | `run_id`, `session_index`, `first_seq`, `n_frames`, `t_start`, `t_end`, `data` bytea |
| `ranking_sets` | selection set | `run_id`, `session_index`, `seq`, `set_index`, `pool_index`, `start_x`, `start_z`, `timed_out`, `response_time`, `first_harvest_time`, `points` (what the set paid; 0 in a practice session), `paused_seconds` (real seconds the game was held still while the set was live), `set_size`, `correct_pairs`, `total_pairs`, `bushes` jsonb (one object per bush) |
| `feedback` | optional free text from the final screen | `run_id` (primary key: one per run, a second submit replaces it), `text` (1 to 5000 characters), `created_at`, `updated_at`; written by `server.save_feedback`, which accepts the run's token also after the run is finished |
| `worlds`, `releases` | registered world hash / allowed build commit | filled by a release script, read by `run-start` |

Unique keys make every upload idempotent: `(run_id, session_index, seq)` for `events` and `ranking_sets`, `(run_id,
session_index, first_seq)` for `trajectory`. `harvests` is a derived view/step, not an uploaded table. Event types are today's
(`session_start/end`, `pause/resume`, `harvest_press/release/pause/resume`, `fruit`, `focus_*`, teleports, selection sets) plus
`resume` and `upload_pause`/`upload_resume`; the old `note` strings move into `payload`.

## 2. Trajectory chunk format

Built: `scripts/trajectory_codec.py` (the format is in its docstring; `test_trajectory_codec.py` pins it byte for byte with a golden
chunk). Per frame `[t, x, z, yaw, pitch, keys]` quantized (**time 1 microsecond**, x and z 0.01 world units, yaw and pitch 0.02
degrees; the steps are in the chunk header), each column delta-coded against the previous frame, zigzag-varint encoded, then raw
DEFLATE (RFC 1951: .NET's `DeflateStream`; Unity 6 has no `ZLibStream`). The header holds magic, version, frame count, `first_seq`,
the three steps and a CRC32 of the uncompressed bytes. Time is 1 us, not 1 ms, because `replay.verify` re-derives frame-level
harvest decisions from the frame times (DECISIONS has the measurement); on 76 real debug logs the quantized replay verified exactly
as often as the originals, at about 3.5 B/frame. Rounding is half to even (`Math.Round`'s default), so the C# encoder can match.
The C# codec is tested against the golden bytes and a Python-produced fixture in phase 3. Compression in WebGL
(`System.IO.Compression`) must be confirmed early in phase 5.

## 2b. Local layout (the developer mirror), `scripts/rundata.py`

One folder per session, one file per table, the same columns as the database (`events.csv`, `trajectory.csv` of the quantized
values, `ranking_sets.csv`, `session.json` = the `sessions` row, `run.json` above them). `rundata.py`
reads and writes it (a cut-short last line is dropped and reported, anything else bad is an error); `replay.load_session_log`
reads it (the legacy DataLogger folder format and its loader and converter are gone). `pull` also writes the world files the run's sessions used into `<out>/_worlds/<sha8>_<name>`, taken from git at the run's build commit (a browser never archives worlds); replay looks there. The
migration is `supabase/migrations/20261029000000_online_data.sql` (with `20261029000100_online_functions.sql`; applied to the project and run
by `test_server.py` against a real PostgreSQL).

## 3. Upload protocol (built and tested locally)

Four Edge Functions (`supabase/functions/`; `feedback` was added 2026-11-02, see below; Deno, `verify_jwt = false` and an `apikey` header filter as in `evidence_integration`),
all POST with a JSON body, each a thin wrapper (`_shared/handlers.ts`: validation, chunk decoding) over a function of the
unexposed `server` schema (`migrations/20261029000100_online_functions.sql`: authentication, idempotent inserts, gap checks, resume
state), reached over a direct database connection (`SUPABASE_DB_URL`). Errors: 400 `invalid` / `invalid_chunk`, 401 `unauthorized`,
403 `unknown_build` / `unknown_world` / `unknown_experiment` / `prerequisite_unmet`, 409 `no_session` / `session_gap` / `gap_events` / `gap_trajectory` / `overlap_trajectory` /
`gap_trials` (the client's sequence numbers disagree with the server: re-sync through `run-start`), 413, 500 `internal`.
- **`participant-start`** `{build, prolific_pid?, consent_version?, consent?: {version, signature, at}}` logs a participant in (a returning Prolific ID gets a
  fresh participant token, the old one stops working) and returns `{participant_id, token, experiments: [{code, title, n_sessions, status (none, in_progress,
  finished, terminated), sessions_done, unlocked}]}`: the menu, for the experiments the build offers (`release_experiments`). With a consent version and no
  consent of that version on file the answer is `{needs_consent: true}` and nothing is created; send the `consent` to log in. Consent is stored once per
  participant and version. Without a version no consent is asked (a development build).
- **`run-start`** `{build, participant_id, participant_token, experiment, expected_sessions?}` (`expected_sessions`: a reduced run of a development release, 403 `reduced_run_not_allowed` otherwise; DECISIONS "Reduced runs") starts the participant's run of an experiment, or continues its unfinished run
  with a fresh run token (the old one stops working). A new run needs the experiment's prerequisites (`requires`) finished (403 `prerequisite_unmet`);
  an experiment the build does not offer is 403 `unknown_experiment`. Returns
  `{run_id, token, status, experiment, resume}`; a finished run is not rerun: it returns its status and the experiment's completion code (the menu's "Completed" screen), no token. A build commit not in `releases` is refused;
  every commit that touches a run is kept in `runs.build_commits`; a dirty build is accepted and flagged.
- **`append`** `{run_id, token, session_index, session?, events?, trajectory?: [base64 chunk], plan?, trials?}` returns
  `{ok, events_next, trajectory_next, trials_next}`. **A 200 means every row of the request is stored** (all or nothing). Repeats of
  stored rows are harmless; a gap, or a chunk that overlaps a stored one without being identical, is a 409. The server decodes
  every chunk itself (checksum, frame count, time order) and takes `first_seq`, the time span and the last frame from it, never from
  the client. A session's first append carries its row (a world hash not in `worlds` is a 403); later appends may
  update `ended_at`, `completed`, `foraging_points`, `ranking_points`, `frame_stats`, `display` and nothing else. Requests for one run are serialized
  (advisory lock).
- **`run-finish`** `{run_id, token}` returns `{ok, problems, completion_code}` (the experiment's code from `experiments.completion_code`, a dummy until one is set,
  returned even when `ok` is false); with no problems the run is marked finished and accepts nothing more. It checks the session count against the build's
  `release_experiments.n_sessions` for the run's experiment, that each session is
  complete and has a `session_end` event and a trajectory, and that the indices are contiguous.
- **Resume state** (`run-start`'s `resume`, from the rows): `session_index`, `name`, `completed`, `foraging_points`, `pose` (the last
  frame), `last_event_t`, `running_total`, `fruits_taken` (bush -> count), `open_bout_tree`, `held_seconds`, `breaks`, `sets_played`, `ranking_points` (the sum of the in-progress session's sets' points; each `previous` entry carries `foraging_points` and `ranking_points`) and the three `*_next` sequence numbers (`sets_next` for the selection sets).
- **Tools:** `scripts/server_client.py` (the reference client, and `upload_session` to push a local-layout session in batches),
  `scripts/database.py` (`register-release`, `register-worlds`, `runs`, `pull` = a run back into the local layout of section 2b). **Analysis download:** `scripts/database.py download` reads every run (a read-only transaction, the password pasted; `human_data.py` keeps the tables and `load`), writes the raw layout under `ForagingData/<run>/` and the tidy tables `ForagingData/humans.sqlite` (participants with Prolific ID, signed name and feedback; sessions; events and the `fruits` view; selection sets); `load(exclude=[...])` filters participants by ID or name.

Still the client's job (phase 3): an `IDataSink` with the three implementations, the in-memory queue with backoff and the
pause-until-acknowledged overlay (grace window in `SessionConfig`), the cadence (events within about 1 s, trajectory every 5 s,
everything on session end and on page unload), and the unload flush for WebGL.

### Deploying (done once for `emdgczidpqdhftzujyte`; repeat after a change)

**Since 2026-11-18 the secret-bearing steps below go through `scripts/database.py`** (`migrate` instead of `db push`, `deploy-functions` instead of `functions deploy`, `set-secret` instead of `secrets set`, each asking for its secret at a hidden prompt; `docs/DECISIONS.md`, "One database script"). The Supabase CLI commands in this section are the history of how it was first done.

The CLI is the one in `evidence_integration/task_backend/node_modules/.bin/supabase`; `supabase/config.toml` (from `supabase init`) has
`verify_jwt = false` for the functions. Facts learned doing it: **no Docker and no database password are needed**: after
`supabase link --project-ref emdgczidpqdhftzujyte` (the CLI is logged in), `db push`, `db query --linked "<sql>"` / `-f file.sql` and
`migration list` reach the database through a temporary login role, and `functions deploy participant-start run-start append run-finish feedback --no-verify-jwt
--use-api` bundles on Supabase's side (the `npm:postgres` import and the relative `_shared/` imports both worked). `db push` prints a
harmless "failed to cache migrations catalog ... Docker" warning. Edge Functions get `SUPABASE_DB_URL` and the publishable key from the
platform (the direct connection and the `apikey` check both worked). `ALLOWED_ORIGIN` (optional secret) restricts CORS to the game's
web origin. Worlds are registered by SQL (`db query --linked -f`, the hashes of `Assets/StreamingAssets/Experiments/*/*`) or with
`database.py register-worlds` (asks for the database password at a hidden prompt); experiments with `register-experiment --code CF --title "Complex Features" --requires TUT [--completion-code ...]`;
a release with `register-release --commit <hash> --experiment FOR` (each experiment's session count is read from its asset at that commit). **Re-register worlds after regenerating them.** The publishable key is in the
dashboard (API Keys) or `supabase projects api-keys`: that listing also prints the secret keys, so do not paste its output anywhere.

`scripts/server_smoke.py` runs one throwaway run through every endpoint and prints the latency of each call; it needs a release
`smoke-test` offering an experiment with 1 session (register it, run, then `delete from public.runs where build_commit = 'smoke-test'` and delete the
release). First results: all 12 checks pass; the public roles can select, insert or execute nothing and all 9 tables have RLS;
calls took 0.3 to 1.1 s, the slower ones probably cold starts, which the grace window before a pause must tolerate (several seconds).
Supabase's GitHub integration is connected to the repo; whether it deploys on push, and what it would redeploy, has not been
checked (the remote migration history already lists both migrations, so a push should find nothing new).

**Experiments (2026-11-06), what to run before a release works:** apply the migration `20261106000000_experiments.sql` (`supabase db push`), deploy the new
function (`functions deploy participant-start --no-verify-jwt`, and the others, whose code changed), register the experiments
(`database.py register-experiment --code TUT --title Tutorial --order 1 --completion-code <code>`, then `--code CF --title "Complex Features" --requires TUT --order 2 --completion-code <code>`),
register the worlds (`register-worlds`: the files are now in `Assets/StreamingAssets/Experiments/<code>/`) and the build
(`register-release --commit <hash> --experiment TUT --experiment CF`). The deployed old client stops working at the migration.

### Deploying the game (GitHub Pages)

The Unity build is static files; a CI runner cannot make it (it needs your licence), so it is built locally and published as one
fresh commit to a separate Pages repository (`scripts/deploy_webgl.sh`; a build is tens of megabytes of binary that does not delta, so
history would grow by that much per deploy).
1. In `Assets/StreamingAssets/online.json` set `"enabled": true` (the URL and the publishable key are already there; the build refuses
   to run in a browser without it). Registered worlds must match the ones in the build (`database.py register-worlds` again if
   they were regenerated).
2. Commit the code (and push it), build (step 3), then register everything with one command: `./venv/bin/python scripts/database.py publish --build Builds/web [--dry-run]`.
   It reads the experiments from the catalog (code, title, prerequisites, menu order), the commit from the build's own `StreamingAssets/build_info.json`, the number of sessions
   of each experiment from git at that commit, and registers the world and selection pool files **of the build** (the files participants download). It keeps a completion code
   already registered (`--completion-code FN=XXXX` sets one) and can be repeated. A new experiment needs no registration step of its own: building it adds it to the catalog and
   the next `publish` registers it. `database.py` is the one script for database operations: it asks for the database password at a hidden prompt every time (the host comes from `POOLER_HOST`, the user from online.json's project ref; a full pasted URL is still accepted), keeps it in memory only (no environment variable, no file), refuses to run without a terminal, shows the project and, for a write, prints the project it writes to (no typed confirmation), and leaves `results/db_<operation>_<time>.log` without secrets (`docs/DECISIONS.md`, "One database script").
   The single commands (`register-experiment`, `register-worlds`, `register-release`) remain for odd cases. A build from a dirty tree is accepted but flagged.
3. Unity: File > Build Profiles (or Build Settings) > WebGL, **not** a development build, scenes `Boot` then `SampleScene` (already the
   list), Player Settings > Publishing > Decompression Fallback **on** (already set in this project), output to e.g. `Builds/web`.
   Switching the Editor to WebGL reimports and the first release build takes several minutes; switch back to Linux afterwards.
4. `scripts/deploy_webgl.sh Builds/web <clone of the Pages repository>`, then run the `git push --force` line it prints, and enable
   Pages for that repository (Settings > Pages > branch, root). The Pages repository can be a separate one (the build files are public,
   the source need not be) or this one: `git clone <url> ~/foraging-pages` and deploy with `--branch gh-pages` (the script refuses a
   Unity project folder and leaves `main` alone; the repository must then be public for free Pages, which also publishes the source).
5. Allow only that origin to call the functions: `supabase secrets set ALLOWED_ORIGIN=https://<user>.github.io` (no path), then test
   the page. `node scripts/webgl_smoke.mjs <build dir> --release --pid X` checks a build locally (patch the copy of `online.json` in the
   build directory to point at a test server).
5b. **Hardware-acceleration gate:** `deploy_webgl.sh` patches the page so a browser rendering WebGL in software sees instructions instead of the game (`docs/DECISIONS.md`, "WebGL: hardware acceleration is required"). A page patched by hand for development: `python3 scripts/patch_webgl_page.py <index.html> --dev` (no gate). Tell participants on the Prolific page to enable hardware acceleration.
6. Prolific study URL: `https://<user>.github.io/<repo>/index.html?PROLIFIC_PID={{%PROLIFIC_PID%}}`.
   **Completion (2026-12-01, supersedes the redirect):** `run-finish` returns the experiment's `completion_code` (`experiments.completion_code`; the same code is registered on every study); the game never leaves the page: the code is shown as text with a Copy button and the participant enters it on Prolific by hand. See "Prolific pipeline and cash out" below.
   A consent / participant-ID screen (`ConsentScreen`, in Unity, browser builds only (desktop builds are for lab use and take `-pid`), text in `StreamingAssets/consent.txt`: **placeholder, replace with the IRB-approved text and bump its `version:` line**) opens every online build; a typed ID is a Prolific-style ID (same registry, so a returning ID resumes) and each visit's signature is stored in `consents` (migration `20261031000000_consent`: apply with `supabase db push`, then `supabase functions deploy run-start`).

### Running the server tests locally (no Docker)

`pip install pgserver "psycopg[binary]"` in `./venv`, and Deno on the PATH (or `FORAGING_DENO=/path/to/deno`; `npm install deno`
gives one). `scripts/test_server.py` then starts a private PostgreSQL 16, applies the migrations and runs the functions with
`supabase/local/serve.ts`; without them the file is skipped. `deno test supabase/functions/_shared/chunk_test.ts` checks the
TypeScript chunk decoder against the Python golden chunk.

## 4. Resume (built and tested)

**Who resumes:** a participant who comes back with a Prolific ID the server knows (`-pid <id>` now; the URL parameter in the browser
build). Each such `run-start` gets a fresh token (the old one stops working), `has_resume` and the server's `resume` state. A run
started without an ID cannot be resumed (there is no way yet to say it is the same person; a stored token for the browser build is
a later option). A finished run gets a notice and no token.

**The state** (`server.resume_state`; its current definition is the latest migration that `create or replace`s it, today `20261116000400_open_break_twice.sql`, since each migration restates the whole function: read that one, not the first, and write the next change as another `create or replace` of the latest text; the first migration of the function is `20261029000100_online_functions.sql`): the latest session's index, name, kind and `completed`; `pose` (the
last stored frame); `clock` (later than every stored frame and event: the session clock to continue from); `running_total`;
`fruits_taken` (bush, count; the k-th fruit pays the pre-drawn reward); `open_bout_tree` (-1 if none); `previous` (completed sessions and scores), for the running totals on the final screen; `gap_seconds` (server clock, from the new
`received_at` columns); `started_at`; and the three `*_next` sequence numbers. It is flat (no nulls) so JsonUtility reads it.

**The client** (`DataPipeline`, `DataLogger`, `ResumeInfo`; `ResumeInfo.Pending` is cleared by `DataLogger` once it has restored the state, two frames after the logger starts, so any other component must read it in its own `Start` or first frame): when `run-start` returns a resume the pipeline restores the running
totals, drops what the loaded scene recorded (`SceneSuperseded`: the scene was started for session 0 before the server answered),
and reloads the scene for the session to continue: the next one when the latest is `completed` (a normal start, its `session_start`
carries `resumed_run`), the same one otherwise. In the same session the logger continues the sequence numbers and the clock, logs a
`session_resume` event (payload: `gap_s`, `stale_s`, `open_bout_tree`, `frames_held`, `has_pose`) before anything else, and two frames
later puts the player at the last pose and view, takes the fruits already taken off their bushes (which ones is not recorded: the
first n; a bush left with none turns spent), sets the score and sets the sun's clock; the selection pool continues from `sets_next`,
restarts at its first unfinished trial and counts the finished trials again. The participant sees "Welcome back"
(`StreamingAssets/instructions_resume.txt`) and presses Enter. If every session is already complete the pipeline calls `run-finish`
and shows a notice. After the last session's end screen, Enter calls `run-finish` once everything is stored (`TryFinish`).
The local copy continues too: `FileSink.PrepareResume` cuts the local files back to the rows the server holds before appending.

**What a resume does not restore:** an open harvest bout and the progress on the fruit being picked (they start over; the bout is
named in the event), which individual fruits were taken. **Hints and instructions on a resume (2026-11-16, migration `20261116000100_hints_and_progress`):** `resume_state` also returns `hints_shown`, the ids of the tutorial hints the session already showed (the `hint_shown` events); a resumed session marks them shown and carries each trigger's count on from them, so a returning participant is not shown the tutorial again. The session's instruction page is not shown on a resume either: the welcome-back page takes its place (`instructions_shown` / `instructions_dismissed` events record which page, `kind` `instructions` or `welcome_back`). The resumed world is covered (black, fading out) until the pose is back, so the start of the world is not seen for the frames before the player is put back. **The menu's bar and time left (updated 2026-11-16, migration `20261116000500_menu_time`: the standing also returns `session_foraging_seconds` and `session_rankings`, see DECISIONS)** count the time in the current session: the experiment standing (`participant-start`) has `session_progress`, the foraging clock (logged clock minus the time held in selection breaks) over the session's `sessionDuration`, from `server.session_progress`; the bar is (`sessions_done` + `session_progress`) / `n_sessions`. **A selection in progress is played again (2026-11-16, migration `20261116000000_open_break_resume`):** `resume_state` also returns `open_break` (the number of the break the data stops inside, 0 if none), `open_break_leaving` and `open_break_sets_done` (its sets already scored); `breaks` is now the number of the last break begun, and the pool continues from `sets_next` (the scored sets: a set shown but not scored is shown again). The resumed game logs `session_resume`, then a `rank_break_end` with `aborted` true (so the starts and ends stay paired, which the held-clock sum relies on), and starts that break again at once after the welcome screen from its first unscored set, at the stored pose: a `rank_break_start` with `resumed` true and the same `break` and `leaving` numbers, the arc where it first stood, a full countdown, the picks of the interrupted try not kept (they stay in the log; no `ranking_sets` row is written for the try). A break whose every set was scored is only closed. `replay.py` ends the set of an interrupted try at its break's aborted end; `validate_run.py` leaves an interrupted try out of the set-event counts and exempts a resumed break from the cooldown and the tile-change rules. The
frame statistics of a resumed session count only its later frames. An abandoned session (Escape, or the Editor stopped) logs a
`session_end` with `completed` false; if it is later resumed, its events continue after that `session_end`.

**Resume checklist (2026-11-16; add to it when something is missed).** Audit a resume by starting from what the player sees and what the game decides, not from what the restore code restores: list every number a screen shows (the score plate, the timer, the end screen's foraging, selection and total, the menu's bar and time left, the hints) and every counter a rule uses (the leaving count and the schedule, the break and set numbers, the pool position, the cooldown, the harvested bushes, the hints' trigger counts); for each, name where the running game keeps it, where a resume gets it from (the server's `resume_state`, a log event, or nowhere) and whether the two always agree. Check the **practice** session (the tutorial) separately: what is paid and what is shown differ there (the end screen's selection score is the sets' worth, `SelectionBreak.Points`; the paid points, `PaidPoints`, are 0), which is how the end screen restarted from 0 after a reload. A test for a restored value should use a practice session as well as a paid one. Known not restored, accepted: the cooldown after the last selection, the progress on a partly harvested bush and on the fruit being picked, which individual fruits were taken, the idle hint's standing time, the sound.

**Replay and analysis:** a `session_resume` event is a discontinuity. `replay.py` starts the harvest state empty at the first frame
after it, takes the fruit counts and total from the logged events (the fruits of the gap, after the last uploaded frame and up to the
resume, have no frames and are only in the log), and `verify` leaves the events of the gap out. The clock `t` stays monotone; the
trajectory has no frames in the gap. Limits on the gap and the number of resumes are still deferred: `gap_seconds`, `gap_s` and the
count of `session_resume` events are what to apply them to.

## 5. Phases (each ends with a verification; commit points are the PI's)

0. **Prerequisites (PI):** create the separate Supabase project, `supabase link` from the repo (a new top-level `supabase/`
   directory); keys stay out of git. Decide where the release registry is edited.
1. **Schema and codec (Python only). Done.** Migration, codec and tests, local layout with reader and writer,
   `replay.py` and `visibility.py` reading the online layout (`fields(event)` replaces the `note` parsing). Not done: the `pull`
   script from the database (needs phase 2's server; it will write this same layout). *Verified:* `scripts/run_tests.py --fast`
   (97 passed); 76 real debug logs verify as before after quantization; the SQL parses.
2. **Server. Done locally.** Functions, release/world registry, reference client, admin and pull. There is no Docker here, so the
   tests run a real PostgreSQL 16 (`pgserver`) and the real functions under Deno instead of `supabase start`. *Verified* (20 tests in
   `test_server.py`): idempotent repeats, gaps, overlaps, damaged chunks, all-or-nothing requests, concurrent duplicate uploads, token
   rotation, resume state against known events, finish, and a session uploaded in batches then pulled back equal to the original.
   The public roles (`anon`, `authenticated`, created in the test database) are refused every table and every `server` function. Not verified: Supabase's own role setup and everything on a real project.
3. **Client recorder. Done (2026-10-29).** `DataLogger` records rows and batches them (events within a second; trajectory every 5 s
   online, every second offline) to `DataPipeline`, which owns a `FileSink` (the local layout, always) and an `HttpSink` (the queue,
   one request in flight, backoff on network errors and 5xx, a 4xx stops uploading with a message), starts the run (`run-start`), and
   gates the game with `PauseGate` (the only writer of `Time.timeScale`; `pause` events carry a `reason`: `instructions`, `upload`, `pointer` (browser) and
   their combinations joined by `+` (`upload` also covers the Connecting, Finishing up, error and completion screens); this replaces the planned `upload_pause`/`upload_resume` event types). Leaving a session's end screen and
   quitting wait for the drain. Selection sets go through the logger.
   `harvests.csv` and `manifest.json` are gone (derived / replaced by the session row); `note` strings became JSON payloads.
   `online.json` in `StreamingAssets` (`enabled`, `url`, `apikey`, `uploadInEditor`; committed with `enabled: false`) or `-onlineUrl` /
   `-onlineKey` / `-pid` on the command line turn uploading on. *Verified:* the C# codec decodes Python's chunks and Python decodes C#'s
   (the golden chunk re-encodes to identical bytes); a Linux standalone build on a private Xvfb display wrote the local layout, `scripts/rundata.py`
   read it and `replay.py` verified it; the same build uploaded a run to the real Supabase project and the stored rows (events,
   decoded trajectory, plan, trial, session rows with completion) equal the local copy; against a local server frozen with SIGSTOP in the
   middle of a session the game paused on "Saving your data..." and, when the server thawed, resumed with nothing lost (the DB equals
   the local files); a build whose commit is not registered shows the refusal; a wrong server shows "Connecting...". Not verified:
   no resume (phase 4), mouse and keyboard play (only the instruction and end screens were driven), WebGL, a participant who closes
   the window mid-upload on Windows.
4. **Resume. Done (2026-10-30).** Server state, client restore, replay and the finish call (section 4). *Verified* with a Linux build on
   a private display against a local server, killing the build with SIGKILL as a crash: a session killed 9 s in (last frames 3.5 s
   stale) came back at the right clock (the countdown continued), the data is continuous (sequence numbers, monotone `t`, the DB equal
   to the local copy, replay verifies); a session boundary resume starts the next session normally; a session killed in its second
   trial came back with the same trial order, restarted that trial and went on to the third (the trial rows continue); a run injected
   with fruits and a pose came back with the score restored (36), the bush spent, and the player at the bush facing it; a run whose
   sessions were all complete was closed with `run-finish` and showed a notice, as did a finished one. Not verified: the Enter on the
   last real end screen (`TryFinish`; only its `run-finish` call was exercised, through the all-complete path), a resume on another computer,
   a resume with Space held, WebGL.
5. **WebGL port. Built (2026-10-30); needs your real-browser check.** A new first scene, `Boot` (`Bootstrap`), fetches every file in
   StreamingAssets into memory (`StreamingData`: the common files named in `streaming_files.txt`, which `BuildInfoWriter` writes before each build, at the start, and an experiment's own files when the participant chooses it, 2026-11-06),
   waits for a click (the gesture that starts pointer lock, audio and fullscreen) and loads the game scene; on desktop it hands over at
   once, and playing `SampleScene` in the Editor skips it as before. In a browser: no local copy (`FileSink` is skipped; without a
   server the game says so), no command line (`?PROLIFIC_PID=` or `?pid=` in the address; `?onlineUrl=`/`?onlineKey=` only in a
   development build), no world archive, request timeouts by `Abort` (UnityWebRequest's own timeout is not honoured), and a
   `PointerLockGuard` that holds the game behind "Click to continue" whenever the mouse capture is released (Escape). *Verified in
   headless Chromium with software GL (`scripts/webgl_smoke.mjs`):* a development build and a release build load, fetch the files,
   show the click prompt, load the game scene, run the practice session (timer, terrain, fruit, instruction and end screens), go on
   to a selection break, and upload to the server as `WebGLPlayer` (events, trajectory, sets, a resume with `session_resume`); the release
   build was served **without** `Content-Encoding` headers, as GitHub Pages does, and loaded through Unity's decompression fallback.
   *Sizes (release):* `.data` 12.8 MB, `.wasm` 8.4 MB, framework 78 KB, loader 118 KB (compressed), StreamingAssets about 20 MB raw
   (the five worlds compress about 2.4x): about 41 MB, no file near GitHub's 100 MB limit. *Not verified, needs a real browser:* pointer
   lock and Escape, fullscreen, audio after the click, mouse feel (the look sensitivity may need recalibrating), frame rate and
   timing, Safari and Firefox, a low-memory laptop, closing the tab mid-upload (no unload flush was built; the last second of
   events and five seconds of frames may be lost, and resume covers it). Headless Chromium cannot take pointer lock.
6. **Cleanup and docs.** Delete the old `ForagingData/` debug folders (PI approved, after phase 3), rewrite CLAUDE.md "Data logging"
   and `docs/SCIENCE.md` "Data", `/adversarial-review` before each commit, restore the design session durations (currently a
   temporary 15 s). Prolific integration (code, redirect, `PROLIFIC_PID`, returning-participant check) follows this plan.

## 6. Open items

- Yaw/pitch quantization step: derive from `lookDegreesPerCount` x `lookSensitivity` (the PI accepted "no coarser than one count").
- Grace window length before a pause (a `SessionConfig` field).
- Resume limits (maximum gap, number of resumes): deferred, set from pilot experience.
- Minimum-performance gate for the browser (a frame-rate or GPU check before the study starts): before the first pilot.
- Load test: `scripts/load_test.py` (N participants in real time at the game's upload cadence; usage in its docstring; register its commit as a release offering `--experiment` with 1 session and delete its rows afterwards). **2026-10-31, project `emdgczidpqdhftzujyte`, 20 participants x 60 s:** the first run had 33% 500s because every warm Edge Function isolate held its own direct database connection (48 idle of a limit of 60); with `idle_timeout: 2` in `db.ts` the second run had no errors and no retries (append median 1.0 s, p95 1.2 s, one call of 6.2 s; run-start/finish about 1 s). The secret `FORAGING_POOLER_URL` (the transaction pooler string, port 6543; `db.ts` prefers it) is now set. **50 participants x 60 s through it:** 3,051 appends, median 0.64 s, p95 1.2 s, p99 2.0 s, max 4.4 s; run-start and run-finish about 0.6 s; one transient 503 (one retry) and one call over the 4 s grace window; all 50 runs finished. Not tried above 50; rerun at the target size before a larger launch.
- Prolific: the completion code is a dummy (`DUMMY-COMPLETION-CODE`) until the study exists; then `database.py register-experiment --code <PCX|PSC|PSP> ... --completion-code <code>` (the same code on each; no redeploy of the game; the server reads `experiments.completion_code`, not a secret). Not built: a flush when the tab is closed mid-upload.
- Where the release script runs and who registers world hashes and commits.


## Feedback field on the final screen (2026-11-02)
A browser's final screen (`DataPipeline.ShowComplete`) shows the completion code (not for a practice experiment, `countsTowardTotal` off: TUT shows no code, points or Prolific button) and, for a run whose token this page holds, an optional multi-line
box (`FeedbackScreen`) with a Send button; the text goes to the `feedback` function (`{run_id, token, text}` -> `{ok}`; migration
`20261102000000_feedback.sql`, `handlers.ts: saveFeedback`, `server_client.Client.feedback`). The mouse is released for the screen
(`PointerLockGuard.Suspended`); since 2026-12-01 the screen has no Prolific button or redirect (see "Prolific pipeline and cash out"). Skipping it costs nothing: the code is
shown first. Retries on network errors until it is stored; a second Send replaces the first. Deploy: apply the migration, `supabase functions
deploy feedback --no-verify-jwt` (config.toml has the entry), then the new build. Free text can contain personal information: the IRB text
should say so; feedback is tied to the run (and so to the Prolific ID through `pid_registry`).

**Optional TODO: a scoreboard on the final screen** (not built). Ask whether to show the score, then a ranked high-to-low table with the
participant's own row, and "..." down to it when long. Design notes: a public, anonymised read endpoint (rank and score, "You" for the
participant's row; no Prolific IDs); a stored yes/no per run (new column or table); the total computed on the server from `sessions.foraging_points` plus `sessions.ranking_points`
(sessions that are not practice), as the final screen adds it; rank only runs of the same
release (the frozen pilot build), among all finished runs with only opted-in rows listed (so ranks are true); the completion code and the Prolific
return must not wait on it; consent/IRB text must cover showing a score to others; mention of the scoreboard in the instructions may change motivation.
About a day of work plus a browser test.


## Selection breaks (2026-11-13)

A foraging session can contain selection breaks (`SelectionBreak`, DECISIONS "Selection breaks inside the session"). Nothing about the tables changes except what is stored in them:
- **Events** (free-text `type`, JSON `payload`): `rank_break_start` (`break`, `switches`, `tile`, `pool_index`, `sets`), `rank_set` (`break`, `set`, `fruits`, `bushes`: id, x, z, radius, shape of each bush of the arc: they
- **Scheduled leavings** (`SessionConfig.selectionLeavings`, 2026-11-16; empty in FOR and TUT since 2026-11-18, where every qualifying leaving is due, `selectionEvery` 1, and `rank_leaving`'s `due` is true at each; the rule that a leaving qualifies only after `selectionMinBushes` bushes harvested since the last selection is the game's, the data keep their columns): `rank_leaving` (`n`: the qualifying patch leaving's number from 1 through the session, `tile`, `due`: a selection is now due) is logged at every qualifying leaving, and `rank_break_start` carries `leaving` (its number) after `sets`. A resume continues the count: `resume_state` returns `leavings` (the last `rank_leaving` number) and `leaving_due` (that leaving made a selection due that had not begun, which then still comes), migration `20261116000200_leavings_resume` (an older server, or a log without `rank_leaving`, falls back to the schedule number of the last break).
  are not in the world file), `rank_go` (the end of the harvest block of a set), `rank_set_start` / `rank_pick` / `rank_set_end` with a `break` number, `rank_break_end`. In the minigame style (2026-11-30) a pick is a [Space] press or a click on the bush under the cursor (`rank_pick`; the cursor moves with the mouse or the arrow keys; 2026-12-02), a pick taken back is `rank_unpick`, [Enter] with all picked is `rank_confirm`, `rank_set_end` has `confirm_time`, and the `rank_set` payload has `minigame` and `ground` (0 arid, 1 grassland, 2 swamp); there are no harvest bouts or `fruit` events in a break. `input_ignored` (`keys` bits: 1 W, 2 S, 4 A, 8 D, 16 Space: keys that were down when the mouse came back, ignored until up; no key reaches the game while the mouse is not connected, `PlayerController`). **Look input (2026-12-02):** `look_sensitivity` (`multiplier`, `source` "start" at every session start or "key" for a [-]/[+] press: the participant's mouse look speed), `look_spike` (`dx`, `dy` raw mouse counts, `dt` frame seconds, `source` "look" or "cursor": a mouse movement `MouseFilter` rejected as impossible; the first 300 of a session) and `look_spike_total` (`n`, before `session_end`, when there were any). The trajectory's `keys` bits 8 left, 16 right, 32 up, 64 down are the arrow keys as `ArrowKeys` read them (the view, or the selection cursor); `scripts/look_input.py` summarises all of it per session. With `allowPause` off: `mouse_lost` / `mouse_regained`; `away` (`from`, `clock`, `seconds`, `session`, `skipped`: the clock `t` jumped by `clock` after the frame at `from`, `AwayCatchUp`); `rank_skipped` (a selection missed entirely while away: `n`, `scheduled`; its `rank_due` has `skipped: true`). `docs/DECISIONS.md` "The game keeps running when the mouse is released". The selection bushes have tree ids
  **Shuffled session order (2026-12-08):** an experiment with `shuffleSessions` (PCX) logs a `session_order` event at every session start (`order`: the session names in the participant's order, `index`: the current position); the order is a function of the participant id and the experiment code (`scripts/session_order.py`), so it is also recomputable. A new event type: no column changed.
  **The dense selection (2026-11-25/26):** `rank_due` (`n`, `scheduled`, `elapsed`) is logged when a scheduled selection starts; the `rank_set` payload adds `stage`, `disc_texture` and, for a tipped stage, `up_x`, `up_y`, `up_z` (the stage's normal: its bushes grow out of it; replay and visibility read it, a log without it means upright); `rank_set_end` has `correct_pairs` = how many of the picks are among the grid's best k, `total_pairs` = k (hits and k, not pairs), `points` = the 0 to `selectionTopKPoints` score (0 in a practice session), `score` = the score before the practice rule, `paid`, `picked`, `pick_times`, `timed_out`; a selection cut short is scored on the picks made (`SelectionSets.TopKScore`, `selection.top_k_score`).
  `world bush count + pool id` and pay 0 (their `fruit` events carry reward 0, so the running total does not move).
- **Sets** are rows of `ranking_sets` of the foraging session (`set_index` = sets played so far in the session, `pool_index`, `bushes` JSON, points).
- **Tutorial hints** (a session with a hints file): `hint_shown` and `hint_dismissed` events (`id`, `trigger`, `n`). **Untimed start and objectives (2026-12-04):** a session with `clockHeldAtStart` (TUT) holds the session clock at 0 and hides it until a hint marked `!start_clock` is dismissed, which logs `clock_start` (`hint`); the logged clock `t` keeps running, so everything before `clock_start` is held time (`resume_state.held_seconds` includes it, migration `20261204000000_clock_start`, and returns `clock_started`; `validate_run.py` `check_clock_start`, `_foraging_time(t, breaks, start)`). `objective_added` (`hint`, `n`, `text`), `objective_reworded` (`hint`, `text`) and `objective_checked` (`hint`, `count`) log the Objectives column. `score_reset` (`hint`, `before`) logs the foraging score going back to 0 (the tutorial's timed lesson; the totals after it count from 0). `controls_shown` / `controls_hidden` (`source` "auto" or "key", `selection`) log the main sessions' controls bar (`controlsToggle`). `memory_aid` (`tree_id`, `total`) logs a fully harvested bush getting its fruit and total back (`memoryAid`; also when a resume restores a spent bush). No columns changed. A selection break may fall before `clock_start` (the tutorial's first selection is at a patch leaving): that time is part of the untimed start, counted once (`resume_state` takes the breaks that began inside it out of the sum; `validate_run._foraging_time` counts a break only from the clock start on). A hint is a pause popup, so it also appears as the usual pause/resume events; one that opens during a selection set stops that set's clock like any other pause (`paused_seconds` of the `ranking_sets` row).
- **Time.** `t` is unpaused session seconds and keeps running through a break; the foraging clock is `t` minus the break windows (`rank_break_start` to `rank_break_end`).
- **Resume.** `server.resume_state` also returns `held_seconds` (the sum of the windows, a break the data stops inside counted to the last thing heard), `breaks`, `sets_played` and `ranking_points`; the game continues
  the foraging clock from `clock - held_seconds`, the break numbering, the pool position, the set rows and the end screen's selection points. A break the data stops inside is closed at the resume with an `aborted` `rank_break_end` and played again from its first unscored set (`open_break*`; migrations 20261116000000 and 20261116000400: a second reload before the break is played again still finds it open, `open_break_end_logged`).
- **Points.** `server.run_points` is the sum of `foraging_points + ranking_points` over the run's completed, non-practice sessions. The `session_end` event's payload carries both too.
- **Migrations to apply before any data is collected** (after `database.py backup`): `20261112000000_ranking_sets.sql` (the set columns) and `20261113000000_selection_breaks_resume.sql` (resume fields and run points).
  (Both are old by now and `20261114` to `20261116000400` follow them; whether each is applied to the Supabase project is read from `supabase migration list`, not from this text. `scripts/test_resume_breaks.py` was deleted 2026-11-16: `scripts/test_resume_sql.py` and `test_server.py` cover the resume rules.)
- **Replay.** `replay.py` appends each set's bushes (from `rank_set`) to the world's table and replays break windows with the aimed, quick rule; `visibility.py` keeps the real bushes and adds the current set's.


**Rank sets (2026-12-15; docs/RANK_PROBES_PLAN.md).** A pool set may be of kind `rank` (four bushes in a row at one distance; the pool file's set also carries a `rank` object: `probe` (index), `probeKind` (peaks, transect, rectangle), `purpose`, `roles`, `ties` and `contrasts`: the designed pairs as {better, worse, measure} by pool bush id, the measures `peak order`, `decoy`, `gradient`, `interaction`, `anchor`; `learning_measures.rank_set_measures` reads them). Logged with the same events and the same `ranking_sets` row, no new column: `rank_set` carries `"kind": "rank"` (and `world_view`, `vantage_*` as a choice), the row has `set_size` 4, `total_pairs` the non-tied pairs of the six, `correct_pairs` the pairs ranked correctly (both bushes ranked, the better first: `SelectionSets.ScorePairs`, `selection.selections_to_points`), `points` = `selectionRankPoints` per correct pair (capped with the break's choices by `selectionChoiceMax`; 0 in a practice session), each ranked bush has `rank` 1 to 4, `rank_pick` / `rank_unpick` per click and `rank_confirm` at Enter. A set unfinished at the time limit (`selectionRankSeconds`) is `timed_out` 1 and pays only the pairs already ranked. `validate_run.py` recomputes it; `replay.py` leaves rank sets out of the player's view like choices. A CX2 break is `selectionSets` 7: the grid then six rank sets (one fade for the six).

**Choice sets (the pair picker, 2026-12-10; docs/PAIR_PICKER_PLAN.md).** A pool set may be of kind `choice` (two bushes; the set's `kind` and `pickCount` are in the pool file, absent for every older pool). It is logged with the same events and the same `ranking_sets` row, with no new column: `rank_set` carries `"kind": "choice"`, the row has `set_size` 2, `correct_pairs` / `total_pairs` 1 / 1 or 0 / 1 (1 when the bush picked is worth at least the other less the pool's tie tolerance), `points` = `selectionChoicePoints` for a correct choice, 0 otherwise, and the picked bush has `rank` 1 in `bushes`. A click commits: there is no `rank_confirm` (the `confirm_time` of `rank_set_end` is the pick time). **A miss** (no click within `selectionChoiceSeconds`, 7 s) is a row with `timed_out` 1, `response_time` the limit, no bush ranked and 0 points. A break of the CX2 battery is `selectionSets` = 17 sets in play order: a grid (81 bushes, best 8) then 16 choices; the fade to black and back happens once for the choice block. A choice is seen from a camera in the real world at the pool's `vantage` (a tile's centre; its `rank_set` carries `world_view` true and `vantage_x`, `vantage_z`, `vantage_yaw`, and the bushes' x, z, y are there on the real terrain, not near the player): `replay.py` and `visibility.py` leave them out. `scripts/validate_run.py` recomputes a choice row (`selection.choice_correct`, mirrored by `SelectionSets.ChoiceCorrect`).

## Data logging (as built)

Moved here from `CLAUDE.md` on 2026-11-19 (the former "Data logging" paragraph, verbatim). `CLAUDE.md` keeps a summary of the invariants.

**The online database is the default** (`docs/ONLINE_DATA_PLAN.md`, `docs/DECISIONS.md` "Online data collection"). `DataLogger` records
rows (a trajectory frame per rendered frame: `t, x, z, yaw, pitch, keys`, the state `HarvestManager` reads that frame, quantized by
`TrajectoryCodec`; events: pause/resume with a `reason`, harvest press/release/pause/resume, every fruit, teleports, selection breaks and their sets,
focus changes, tutorial hints (`hint_shown` / `hint_dismissed`), session start/end, each with a JSON `payload`; the session row: the full `SessionConfig`, world hashes, camera, display,
frame statistics, build; one `ranking_sets` row per selection set) and hands them in batches to `DataPipeline`.
The pipeline always writes the **local copy** under `<project root>/ForagingData/<run id>/<session:00>/` (`events.csv`, `trajectory.csv`,
`ranking_sets.csv`, `session.json`, and `run.json` above them: the database's tables as files (a selection set is one `ranking_sets` row with its bushes as JSON in the last column), read by
`scripts/rundata.py`) and, when `StreamingAssets/online.json` is enabled (or `-onlineUrl`/`-onlineKey` are given), uploads the same rows to
the Supabase project (off in the Editor unless `uploadInEditor`). Uploads are acknowledged: if the server leaves data unacknowledged
longer than `SessionConfig.uploadGraceSeconds`, or cannot be reached, the game holds still behind a message (`PauseGate`; a `pause`
event with reason `upload`) until it has stored everything; leaving a session or quitting waits for the drain. Only `PauseGate` may set
`Time.timeScale`. The harvest rule is the range plus the crosshair's hidden circle (`SessionConfig.crosshairRadius`, degrees; the view ray from the camera must touch the canopy's ellipsoid grown by the circle, so pitch counts; `crosshairReleaseScale` widens it for a harvest under way; `selectionCrosshairRadius` (1 degree) replaces it during a selection, so that two bushes of a set (at least 2 degrees apart in the view) are never both touched; 0 = the old 35 degree cone of yaw; `crosshairAlpha` is the drawn crosshair's opacity, `UI/AimCrosshair`). `scripts/replay.py` loads a session folder, re-derives the harvests from the trajectory (mirroring `HarvestManager`)
and checks them against the log: **change `HarvestManager`'s range/bearing/timer rules and `replay.py` together** (and the camera,
canopy or terrain-sampling rules with `visibility.py`). The clock `t` is unpaused session seconds. Trajectory time is quantized to a
microsecond because replay sums frame times (DECISIONS has the measurement). World files are archived once by hash in
`ForagingData/_worlds/` by the Editor and standalone loggers (a browser never archives; `database.py pull` writes the worlds a pulled run
used, taken from git at its build commit, into `<out>/_worlds/`, where replay looks). **The table columns and their meaning are fixed once real data exists — changing them breaks downstream
analysis and comparability.** Add columns only at the end, and say so. `Assets/Editor/BuildInfoWriter.cs` writes the gitignored
`StreamingAssets/build_info.json` (git commit, dirty flag) that the session row and `run-start` read; the server refuses a commit that
is not registered (`database.py register-release`). **Experiments (2026-11-06):** the Boot scene is the experiment menu. A participant logs in once (`participant-start`: Prolific ID on the ID screen, then the consent screen with a typed signature only when the server holds none of this text's version) and gets the menu of the experiments the build offers (`MenuScreen`: Start, Continue, or View code for a finished one (a finished practice experiment, `countsTowardTotal` off, reads a disabled "Done": it has no code), locked ones greyed); choosing one calls `run-start` and loads the game scene with that experiment's sessions (`GameManager.BeginExperiment`); at its end the completion screen (code, feedback, back to the menu) returns to the Boot scene (`DataPipeline.ReturnToMenu`). Without a server the menu offers every experiment of the catalog; the Editor's Foraging > Experiments window (or `-experiment <code>`) plays one without the menu. Each experiment is its own run (`run-start` with the participant token; prerequisites between experiments are enforced by the server; a finished experiment is not rerun but answers with its completion code). `run-finish` returns the experiment's `completion_code` (the `experiments` table, set by `database.py register-experiment`), which the last screen shows before redirecting Prolific participants. **Selection breaks** (`SelectionBreak`): a foraging session can contain selection sets played in place; the log's `t` runs through them (the session clock is held), `rank_break_start` (with `leaving`) / `rank_break_end` bound a break, `rank_leaving` marks each qualifying patch leaving (a resume continues the count from the log) (a break cut short by a reload is closed with an `aborted` `rank_break_end` at the resume and played again from its first unscored set as a `rank_break_start` with `resumed`), (`SessionConfig.selectionLeavings` when set; none in FOR and TUT since 2026-11-18: every qualifying leaving, `selectionEvery` 1, after at least `selectionMinBushes` bushes harvested since the last selection, no cooldown), `rank_set` carries the arc's bush table, each set is a `ranking_sets` row of the session (its `points`: 0 in a practice session); a session's points are two columns of the `sessions` row, `foraging_points` (the harvest points) and `ranking_points` (the sum of its sets' `points`), written at the session's end with the `session_end` payload, the total is their sum; resume restores the foraging clock as `clock - held_seconds` (`docs/ONLINE_DATA_PLAN.md`, "Selection breaks"). **Resume:** a participant who returns with the same Prolific ID (`-pid`) continues the unfinished run of an experiment: `DataPipeline` reloads the scene for the session to continue and `DataLogger` restores the clock, pose, score and fruits taken (`ResumeInfo`; `docs/ONLINE_DATA_PLAN.md`, section 4); the log gets a `session_resume` event, which `replay.py` treats as a discontinuity.


## Prolific pipeline and cash out (2026-12-01)

**Payment: the tutorial pays the fixed amount (PI, 2026-12-04; amounts changed 2026-12-08; supersedes the flow and menu paragraphs below where they differ).** The Prolific listing pays a fixed **$2.00** for the tutorial alone (about 10 minutes, $12 an hour; $1.50 until 2026-12-08), approved automatically. Finishing **TUT** shows the one shared completion code; the participant enters it on Prolific by hand and presses Continue (`code_confirmed_at`). Studies A and B (PCX, PSC) then pay **only a bonus: $0.03 per 100 points** (foraging plus selection points, 200 per test at most; $0.05 until 2026-12-08, $0.04 for part of that day), paid by hand after Cash out (`paymentFinish` 0, `paymentBonus` 0.03, `paymentBonusPoints` 100 in their `ExperimentConfig` assets; the tutorial has `paymentFinish` 2 and no bonus; the end screens show `BONUS_PER_100_POINTS` of `design/common.py`). Estimated pay (0.73 h for the PCX block and about 0.17 h for the tutorial, neither measured; PCX with 15-bush hex patches and 200 points per test): about 9,700 points (harvest everything, tests at 30% of the maximum) pay $2.92 in bonus, about 12,400 (a typical participant, tests at 55%) $3.71 and about 19,300 (a strong one, tests at 85%) $5.80, that is $4.0, $5.1 and $7.9 an hour over the PCX block alone and, with the tutorial's $2.00, $5.5, $6.3 and $8.7 an hour over the whole 0.9 h: under the $7 to $10 aimed for at the low and typical ends (`docs/DECISIONS.md`, "200 points per test and $0.03 per 100 points"). The study page must say the bonus depends on the points earned. A development database with no code registered gives the dummy code at the end of the tutorial and in the menu (migration `20261207000000_dummy_code.sql`), so the Submit code step and the closed studies work the same as with a real code. Server: the completion code is a field of the experiment (`experiments.completion_code`), so the move is configuration: register TUT with the code and clear it on PCX (`database.py register-experiment` keeps an existing code with `coalesce`: clear PCX's with SQL). Menu: four steps (1 Tutorial, 2 Submit code, 3 Studies A, B, 4 Cash out); the Payment column says "$1.50 fixed" for the tutorial and "$0.05 per 100 points" for each study (`MenuScreen.PaymentText`); the tutorial's finished screen shows the code (`MenuFlow.CarriesCode`: the first experiment in the list). `bonus.py` treats TUT as the first study (its fixed payment is Prolific's; its practice points count for nothing) and approves those who finished TUT and confirmed the code.

**The flow** (PI): the Prolific listing says about 20 minutes and pays a fixed $3.00 (was $1.50; Prolific requires at least $8 an hour at the stated time), approved automatically: TUT, then the first study (PCX, "Study A"). Finishing PCX shows the one shared completion code; the participant enters it on Prolific by hand (no redirect: the game never leaves the page), comes back and presses **Continue** in the menu strip, and may then play the other studies (PSC, PSP) for bonus pay, outside Prolific's knowledge. **Cash out** (the menu's lower right button, or step 5 of the strip) asks for the bonus and closes the participant; the PI pays by hand. Bonus = PCX points x `paymentBonus` per `paymentBonusPoints`, plus for each finished PSC / PSP its `paymentFinish` and the same rate on its points ($3.00 fixed, $0.03 per 100 points at the present setting; the menu's Payment column shows them). PSC and PSP unlock when PCX is finished.

**Menu** (`MenuFlow`, `MenuScreen`): a strip of five steps (1 Tutorial, 2 the first study, 3 Submit code, 4 Optional: the other studies, 5 Cash out) with the step to do highlighted; the strip carries the code with Copy and Continue while the code is to be entered (state SubmitCode: the other studies and Cash out are greyed), a note in the later states, and none in the first two. The state is worked out from the standings, `ParticipantSession.CompletionCode`, `CodeConfirmed` and `CashedOut` (a login returns them). A finished study's button reads **View** (its points); a finished study's screen shows the code (and the note "Enter this code on Prolific now ...") only until Continue, afterwards the note "Points are paid as bonus when you cash out". `CashOutScreen` is the confirmation page.

**Server** (migration `20261201000000_cash_out.sql`): `participants` gains `code_confirmed_at`, `cashed_out_at`, `study_id`, `session_id` (at the end). `participant-start` takes `study_id` and `session_id` (the page address's `STUDY_ID`, `SESSION_ID`; the session id is what Prolific's bonus form calls the submission id: **check it on the first real submission**) and returns `code_confirmed_at`, `cashed_out_at` and `completion_code` (once a study that carries one is finished). New functions `confirm-code` (403 `no_code_yet` before a finished coded study) and `cash-out` (403 `code_not_confirmed`), both `{participant_id, participant_token}`, idempotent; `run-start` refuses a new or unfinished run after the cash-out (403 `cashed_out`) but still answers for a finished one. `server_client.Client.confirm_code`, `cash_out`, `login(study_id=, session_id=)`.

**Bonus tools** (nothing is paid automatically): `database.py download` also writes the `payees` table of `humans.sqlite`; `scripts/bonus.py status` lists who confirmed or cashed out; `compute [--out f.csv]` computes the unpaid cash-outs (runs finished before `cashed_out_at`, completed non-practice sessions, foraging plus selection points; rates read from the experiment assets) and writes `<out>.prolific.csv` (`session_id,amount`); `mark-paid <Prolific ID>` records payments in `ForagingData/bonus_paid.csv`.

**Approve and bonus in one batch (2026-12-03; `bonus.py sheet`).** The PI approves and bonuses in one batch after everyone has stopped playing. The steps: `database.py download` (needs the database password at a terminal; nothing else does), then `./venv/bin/python scripts/bonus.py sheet [--out DIR] [--idle-minutes 60] [--force]`, which reads only `humans.sqlite` and writes to `ForagingData/payments/` (gitignored: participant data):
- `participants.csv`: one row per participant: Prolific ID, first start, finished the first study (TUT since 2026-12-04; PCX before), the time the code was confirmed ("submitted code" is the menu's Continue, a statement, not proof that the code reached Prolific), the cash-out time, last server write, `bonus_status`, bonus, paid, a note.
- `approve.txt`: the Prolific IDs to approve (a valid 24-hex Prolific ID that finished the first study, TUT, and confirmed the code), one per line. This is the fixed payment (Prolific's own).
- `bonus.txt`: `id,amount` lines for the bulk bonus, for those not yet in the ledger with an amount above 0.
`bonus_status` of an approved participant: **cashed out** (listed; runs finished before the cash-out count, as `compute`), **stopped** (not cashed out and no server write for `--idle-minutes`, 60 by default: listed *tentatively*, every finished run counts, an unfinished run does not; flagged in the console and the note), **playing** (not cashed out, active more recently: not listed, wait). A valid ID that is still active but not yet approved also counts as playing. "Now" is the time of the download (the modification time of `humans.sqlite`), not the clock.
**The verdict:** `sheet` writes `approve.txt` and `bonus.txt` only when it is **READY**: nobody is playing and the download is at most 10 minutes old. Otherwise it prints NOT READY with the reasons, writes `participants.csv` only and deletes any earlier `approve.txt` / `bonus.txt` (so an old batch is never uploaded by mistake); `--force` writes them anyway. A participant whose Prolific ID is not 24 hex characters (a test name) is never approved or bonused. Nothing is paid or marked paid: after paying, run `mark-paid`. **Unchecked:** whether Prolific's bulk bonus accepts these participant IDs (`compute`'s older `<out>.prolific.csv` writes session IDs, which the bonus form calls the submission id); check it on the first real batch.
**Download paging (2026-12-03):** `human_data._fetch` pages with `limit/offset`; a participant still playing inserts rows between pages, so a row at a page boundary came back twice (`UNIQUE constraint failed: events.run_id, events.session_index, events.seq`). It now keeps each primary key once (inserts only add repeats, never skip a row), and `_store_run` raises a message naming the run if repeated `seq` values still arrive.

**Setting it up (not done yet):** apply the migration (`supabase db push`), deploy `participant-start`, `run-start`, `confirm-code` and `cash-out` (`--no-verify-jwt`), re-register the experiments (`database.py publish` after the build: titles, PSC / PSP requiring PCX) and set the same `--completion-code` on PCX, PSC and PSP, build and deploy the game, then make the Prolific study with the URL `https://<user>.github.io/<repo>/index.html?PROLIFIC_PID={{%PROLIFIC_PID%}}&STUDY_ID={{%STUDY_ID%}}&SESSION_ID={{%SESSION_ID%}}`, the completion code entered by hand (no redirect URL).

**Moving the completion code (2026-12-07).** `database.py register-experiment --code X --title T [--requires ..] --order N --clear-completion-code` removes the code registered on an experiment (without it a registered code is kept: `--completion-code` only adds or replaces); set it on the new carrier with `--completion-code CODE` first. It moved the shared code from PCX to TUT when the tutorial became the carrier. `register-experiment` also rewrites the title, prerequisites and order, so give the ones the experiment has.
