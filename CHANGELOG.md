# Changelog

All notable changes to this project are documented here. Format: [Keep a Changelog](https://keepachangelog.com/),
versioning: [SemVer](https://semver.org/) (0.x: the API may change between minors).

## [1.1.0] - 2026-12-21

Sequence added unilateral (one side at a time) exercises on 2026-11-28; the client now understands them.

### Added
- Models: `ExerciseLibraryItem.unilateral` / `force_sensor`, `ActivityExercise.unilateral` / `side_rest_seconds`, and the left side's own set values `ActivitySet.left_weight` / `left_reps` / `left_duration_seconds` / `left_progression_option_id`.
- `activities.set_unilateral(exercise_id, on, side_rest_seconds=...)` turns the mode on or off for one exercise in one workout; `add_set` / `update_set` accept the `left_*` fields. `exercises.create(..., unilateral=True)` was already sent and is now verified live.
- All fields verified live on throwaway data (created and deleted again).

## [1.0.0] - 2026-12-17

First stable release: the public API (`Sequence`, its resources, the CLI, the exceptions) now follows SemVer.
The backend it talks to is undocumented and can change without notice.

### Added
- Planner phases (`schedules.add_phase/update_phase/delete_phase`).
- Daily metrics: `metrics.daily_metrics/day/create_daily_metric/update_daily_metric/delete_daily_metric/log/delete_record`.
- The User-Agent now carries the project URL.

### Changed
- README: install from PyPI, status and coverage updated; development status `4 - Beta`.
- Not covered on purpose: clearing the planner, plans/packs (403 on Trial), menstrual-cycle tracker.

## [0.2.0a3] - 2026-12-17

### Added
- Goals: `goals.list/get/create/update/delete` (statuses `in_progress` / `complete`; any other value makes the server answer 500), CLI `goals list|add|delete`.
- Read endpoints, experimental because only empty lists were seen: events, notes, milestones; widgets (logbook/slider templates).
- Still not covered: phases, daily metrics, "clear planner", plans.

## [0.2.0a2] - 2026-12-17

### Added
- Planner: notes / milestones / rest days (`scheduled_notes`), events (countdowns), bulk scheduling of a workout on
  weekdays (`schedules.bulk_schedule`, refuses more than 60 workouts unless `allow_many=True`; the server answers
  with dates only, no ids), all live-verified on throwaway objects.
- CLI: global `--allow-writes` plus `planner schedule|unschedule|note` and `workouts delete --confirm`.
- Still not covered: phases, daily metrics, "clear planner", plans, widgets.

## [0.2.0a1] - 2026-12-17

### Added
- **Write endpoints**, each captured and sent live on a throwaway object (then removed): workouts (create, update
  metadata, delete), exercises and sets inside a workout (add, update, delete), planner (schedule a workout, update
  its note, unschedule), custom exercises (create, update, delete), test templates (create, update, delete), test
  results (add, update, delete) and scheduled tests (schedule, unschedule). Resource methods on `activities`,
  `schedules`, `exercises`, `tests`; samples and fixtures for all of them.
- **Backup-before-delete**: every delete needs `confirm=<id>` and first writes the object to the backup directory
  (`Sequence(backup_dir=...)`, `$SEQUENCE_BACKUP_DIR`; 0700/0600). `BackupFailed` stops the delete.
- `docs/api.md` documents the quirks seen: `PATCH /activities/{id}` is metadata only (a body with `exercises` answers
  500), the server does not renumber positions, a test result also creates a scheduled test entry that must be deleted
  separately.

### Changed
- The CSRF header is confirmed (`X-CSRF-TOKEN`); the unverified warnings are gone.
- Destructive endpoints without a backup source are still refused (`NotImplementedError`).
- Still not covered: planner notes, bulk add / clear planner, widgets, plans.

## [0.1.0a3] - 2026-11-25

### Changed
- macOS: the password is read with `/usr/bin/security` first (no repeated Keychain prompts), then `keyring`.
- `httpx` is limited to `<1` (the 1.0 development builds drop APIs used here).
- Project URLs added to the package metadata.

## [0.1.0a2] - 2026-11-25

### Fixed
- `workouts list`: `skip_widgets=1` returns `{}` (not lists) for `widgets`/`measures`; now normalised to `None`.
- **Breaking:** `dashboard` `snapshot.sessions_completed` is now `int` (was `str`), `session_breakdown` is an object with per-category entries (was `str`).

### Changed
- Endpoints confirmed against a live account on 2026-11-25 are now `verified` (activities, exercises, magic number); coaching conversations and two metrics endpoints stay `experimental` because their live bodies were empty.
- Sanitized samples now cover both `activities` variants; `tools/split_samples.py` keeps query variants apart.

## [0.1.0a1] - 2026-11-25

### Added
- Login with session + CSRF persistence (0600) and automatic re-login on expiry.
- Typed, read-only access to every endpoint observed so far (see `docs/api.md`).
- Registry-driven transport: throttle, GET-only retries, honest User-Agent, secret redaction in logs.
- Write safety machinery (`allow_writes`, `dry_run`, `confirm=`); no write endpoints yet.
- CLI: `login`, `logout`, `whoami`, `workouts`, `exercises`, `planner`, `tests`, `dashboard`, `export`, `raw GET`.
- Tools: `sanitize_captures.py`, `lint_samples.py`, `gen_docs.py`.


### Fixed (from the v0.1 review)
- Secrets: any header/key that looks like a secret is redacted (so a custom CSRF header name is covered); pydantic
  errors no longer echo the payload; a bad sign-in response no longer chains the validation error.
- Files: `export` refuses a non-empty directory (`--force` overwrites its own files), never follows symlinks, and only
  restricts permissions on directories it created; the session store only replaces/deletes its own files.
- Path parameters `""`, `.`, `..` are rejected; destructive endpoints must name a path placeholder as `confirm_param`
  and are refused until backup-before-delete exists; a write is never sent without a CSRF token.
- New `OutcomeUnknown` (write timeouts, 502/504 on writes; CLI exit code 3) and `InvalidArgument`.
- The custom `http_client` parameter was removed. Cookie `secure`/`expires` are kept; rotated cookies are saved as soon as a response changes them (and on close; a save failure is only logged);
  `Retry-After` HTTP dates; sign-in redirects such as `/users/sign_in`; login 429/5xx map to `RateLimited`/`ServerError`.
- CLI closes its clients; `login` consults the keyring; `export --all/--force`; `python -m sequence_unofficial`.
- Session file: carries `"kind": "sequence-unofficial-session"`; only such files (or older version-1 files whose keys
  match exactly) are ever replaced or deleted, and a newer `version` is never downgraded.
- Redaction: the configured CSRF header name is always redacted; `session` as a plain JSON key or query parameter is no
  longer redacted (only `session_id`, `_session`, `session_token`, ...).
- Export: a file that cannot be written is recorded in `errors` instead of aborting; duplicate ids are skipped and
  ids differing only by case get distinct file names; race-safe directory creation; symlinked subdirectories are
  refused. `--all` counts only successfully empty months and the manifest has `planner_complete` and
  `planner_stop_reason`; the CLI warns when the walk was incomplete.
- `OutcomeUnknown` from a 502/504 carries the real path. `NotImplementedError` (destructive call refused) is documented
  as intentionally not a `SequenceError`.
