# Electrum Programs

Training program authoring and sync workflow for the **Electrum Performance** app (Exercise.com white-label).

## How it works

1. **Write programs** as YAML files in [`programs/`](programs/). One file per program. See
   [`programs/example-8-week-strength.yml`](programs/example-8-week-strength.yml) for the format.
2. **Assign programs to clients** in [`clients/assignments.yml`](clients/assignments.yml).
3. **Push to `main`.** The GitHub Action in `.github/workflows/sync.yml` validates every program
   file and, once the Exercise.com API is wired up, pushes the programs and client assignments
   to the Electrum Performance app.

```
programs/            one YAML file per training program
clients/
  assignments.yml    which client gets which program (and start date)
sync/
  sync.py            validator + Exercise.com sync script
.github/workflows/
  sync.yml           CI: validate on every push, sync on main
```

## Local usage

```bash
pip install -r sync/requirements.txt

# Validate all program files and show what would be synced
python sync/sync.py --dry-run

# Actually sync to Exercise.com (requires API credentials)
EXERCISE_COM_API_KEY=... python sync/sync.py
```

## Setting up the API connection

The Exercise.com API is not publicly documented; access comes through your white-label admin
dashboard ([how to create an API key](https://www.exercise.com/support/create-api-key/)).

1. Create an API key in the Electrum Performance admin dashboard.
2. Add it as a repository secret named `EXERCISE_COM_API_KEY`
   (GitHub repo → Settings → Secrets and variables → Actions → New repository secret).
3. Get the endpoint documentation from your Exercise.com account rep and fill in
   `ExerciseComClient` in [`sync/sync.py`](sync/sync.py) — every spot that needs
   real endpoint details is marked with `TODO(api)`.

Until the client is wired up, the workflow runs in validate-only mode: it checks that every
program and assignment file is well-formed, so nothing malformed ever reaches a client.

## Program file format

```yaml
name: Program Name
description: One-line summary shown to the client.
weeks:
  - week: 1
    focus: Optional weekly theme (e.g. Accumulation)
    days:
      - day: Monday
        title: Lower Body — Squat Focus
        blocks:
          - exercise: Back Squat
            sets: 4
            reps: "5"           # string: allows "8-10", "AMRAP", "30s"
            rest_sec: 180
            tempo: "31X1"       # optional
            load: "80% 1RM"     # optional
            notes: Optional coaching cue for the client.
            video: https://...  # optional demo link
```

## Assignments file format

```yaml
clients:
  - name: Jane Doe
    email: jane@example.com     # must match the client's login in the app
    program: example-8-week-strength   # filename in programs/, without .yml
    start_date: 2026-07-13
```
