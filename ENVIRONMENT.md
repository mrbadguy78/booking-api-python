# Environment

## Reproducibility

- Python packages: `requirements.in` lists them, `requirements.lock` pins versions and hashes.
- Base images are pinned by digest in `Dockerfile` and `compose.yaml`.
- Source is copied into the image. Nothing is mounted from the checkout, so rebuild after a
  change. The Make targets do this for you.

To update the lock file:

```bash
docker run --rm -v "$PWD:/w" -w /w python:3.12-slim sh -c \
  'pip install -q pip-tools && pip-compile --generate-hashes --strip-extras \
   --allow-unsafe -o requirements.lock requirements.in'
```

## Variables

| Variable | Default | Meaning |
|---|---|---|
| `COMPOSE_PROJECT_NAME` | `booking-<checksum of the checkout path>` | Owns containers, network, volume and images |
| `APP_PORT` | empty (free port) | Host port of the API |
| `POSTGRES_PASSWORD` | `booking-local-only` | Development database password |
| `DATABASE_URL` | set by Compose | Used by the API, migrations and seed |
| `TEST_DATABASE_URL` | set by Compose | Used by tests. The database name must end in `_test` |

Copy `.env.example` to `.env` to override the first-run defaults. All values are synthetic.
Do not put real credentials in `.env`.

## Make targets

| Target | Action |
|---|---|
| `setup` | Build images, start the database, migrate, seed |
| `up` | Start the API, wait until it is healthy, print its address |
| `migrate` | `alembic upgrade head` on the development database |
| `seed` | Insert the seed rows. Safe to repeat |
| `test-scoped TEST=…` | Run one test file or node |
| `test` | All tests |
| `test-unit`, `test-integration` | The two halves of the suite |
| `lint` | Ruff check and format check |
| `analyse` | mypy (strict) |
| `check` | `lint`, `analyse`, `test` |
| `smoke` | Check the running API. Needs `up` and seeded data |
| `down` | Remove containers and network. Keeps the database volume |
| `clean` | Also remove this project's volume and built images |
| `project-name` | Print the Compose project name |

All targets run without a terminal. Waits for service health are limited to 120 seconds.

## Selecting one test

```bash
make test-scoped TEST=tests/unit/test_reservations.py
make test-scoped TEST=tests/unit/test_reservations.py::test_cancel
```

`TEST` must be one `test_*.py` file under `tests/`, optionally followed by `::node`.
Directories, several paths, options and shell characters are rejected. The full suite never
runs as a fallback.

## Direct Docker Compose commands

For a runner that does not use Make. Pass the selector as one argument, not through a shell.

```bash
export COMPOSE_PROJECT_NAME="$(make -s project-name)"   # or any unique name
docker compose build tests
docker compose up -d --wait --wait-timeout 120 test-db
docker compose run --rm -T tests python scripts/run_scoped.py tests/unit/test_reservations.py
docker compose --profile test down --remove-orphans --volumes --rmi local
```

`build` must be repeated after source changes. For unit tests, `up` can be skipped with
`docker compose run --rm -T --no-deps tests …`.

## Exit codes

The single-test runner, through Docker Compose:

| Code | Meaning |
|---|---|
| 0 | At least one test ran and none failed |
| 1 | A test failed |
| 2 | Selector rejected, or collection was interrupted |
| 4 | Node not found, or pytest usage error |
| 5 | No test ran (none collected, or all skipped) |

Make reports any failed recipe as exit code 2 and prints the original code as `Error N`.

## Isolation

Each checkout path gets its own Compose project, so two worktrees have separate databases,
volumes, networks, images and ports. The development and test databases are separate servers.
The test database lives in memory. PostgreSQL publishes no host port. Containers get no host
mounts, Docker socket or host credentials.

Test runs within one project share one test database. Do not run them in parallel.

## Cleanup

`make down` or `make clean` affects only the current project. Run it from the same checkout,
with the same `COMPOSE_PROJECT_NAME`, as the commands that created the resources. Build cache
and pulled base images are shared and stay.

## Continuous integration

`.github/workflows/ci.yml` runs on pull request creation, update and reopening, and on pushes
to `main`. It has four jobs: `unit`, `integration`, `lint` and `types`.
