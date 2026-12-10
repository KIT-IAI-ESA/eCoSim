---
title: Docker
description: Run a simulation with the server and the clients in containers.
---

# Docker

This example runs the *house* simulation with one server and four FMI 2.0 clients in containers:

```mermaid
flowchart LR
  weather -- "T_out, dir_sol_irradiance" --> house
  house -- room_temperature --> heating
  house -- room_temperature --> ventilation
  heating -- control signal --> house
  ventilation -- control signals --> house
```

The models come from `ecosim-test-common`: `ecosim_test_common/resources/fmu_v2/models/house/linux`.

There are two variants of the same simulation. They differ only in where the server stores its
results:

| Variant | Results are stored in | Directory |
| --- | --- | --- |
| `postgres` | a PostgreSQL container | `postgres/` |
| `file` | JSON lines on the host, no database needed | `file/` |

All commands below run in `examples/docker/`.

For a quick run, `./build-and-run.sh` builds the images and runs the `file` variant, `./build-and-run.sh postgres` the
other one. The steps below do the same by hand.

## Prerequisites

Build the images once. They are tagged `localhost/ecosim-*`:

```shell
docker compose --file ../../dev/docker/compose.yaml build ecosim-server ecosim-client-fmu-v2
```

Or, in the repository root, `python dev/build_docker_images.py ecosim-server ecosim-client-fmu-v2`. Without names it builds
all images.

### How the images are built

- every image comes from `dev/docker/Dockerfile`, with `SOURCE_DIR` and `COMMAND_NAME` as build arguments
- each service in `dev/docker/compose.yaml` sets `image: localhost/<service>:latest`; without it,
  compose puts the folder name in front, like `localhost/docker_<service>`, and the examples keep using an older image
- the build installs the package with its dependencies into the venv `/opt/venv` and links its command
  to `/opt/ecosim`, the `ENTRYPOINT`. The exec form of `ENTRYPOINT` does not expand build arguments, hence the fixed path

## Variant: postgres

```shell
docker compose --file postgres/compose.yaml up --abort-on-container-exit
```

The database is a plain PostgreSQL, the server needs no extension. `ECOSIM_DB_IMAGE` sets another
image built on the official `postgres` image, for example TimescaleDB:

```shell
ECOSIM_DB_IMAGE=timescale/timescaledb:latest-pg17 docker compose --file postgres/compose.yaml up --abort-on-container-exit
```

Run `docker compose --file postgres/compose.yaml down` before switching, `up` keeps the existing `db` container.

The run takes a few seconds. It is finished when the server prints `SERVER MEASUREMENT` and every
container has exited with code 0. The last block, `SIMULATION FINISHED`, shows the number of steps and
where the results are.

### Check the results

The database container is kept, so the results can be queried after the run:

```shell
docker start ecosim-example-db
docker exec ecosim-example-db psql -U postgres -d sim_control \
  -c "SELECT state FROM ecosim_example.simulation_state;" \
  -c "SELECT * FROM ecosim_example.module_house LIMIT 5;"
```

The state is `finished` and each `module_*` table has one row per step.

### Clean up

```shell
docker compose --file postgres/compose.yaml down -v
```

## Variant: file

```shell
docker compose --file file/compose.yaml up --abort-on-container-exit
```

The same run without a database.

### Check the results

The results are in `file/results` on the host:

```shell
ls file/results
head -n 1 file/results/module_house.jsonl
cat file/results/simulation_state.jsonl
```

Each simulator has a `module_*.jsonl` file with one line per step, 60 lines for `--steps=60`.
`server_time_measurement.jsonl` has the times that the server prints as `SERVER MEASUREMENT`.
`simulation_state.jsonl` ends with `{"state": "Finished"}`. The folder also has a copy of the run's
`simulation.json`. With the `ecosim` command on the host, `ecosim results file/results` shows the results as a
table, see [Read the results](results.md).

Every line is one JSON object. A measurement of the `house` simulator, shortened to one interface:

```json
{"values": [{"name": "room_temperature", "value": 293.1350272259126}], "timestamp": "2024-01-01T00:01:00+00:00"}
```

### Clean up

```shell
docker compose --file file/compose.yaml down
rm -rf file/results
```

The server container runs as root. With a rootful Docker daemon the files belong to root, so remove them with
`sudo rm -rf file/results`. Rootless Podman gives them to your user.

## Files

| File | Purpose |
| --- | --- |
| `<variant>/compose.yaml` | the server and the four clients (plus the database in `postgres`) |
| `<variant>/config/server_config.ini` | server port and where the results are stored |
| `<variant>/config/simulation.json` | the simulators and how their interfaces are connected |

`simulation.json` is identical in both variants: what is simulated does not depend on where the
results end up.

## Details of the example

No service publishes a port. The clients reach the server over the compose network. Both variants can run at the
same time, also next to something on the host that uses port `1234` or `5432`.

The FMUs are built for x86-64. Every service sets `platform: linux/amd64`, and an arm64 host runs the images
under emulation.

After you rebuild an image, run `docker compose down` before `up`. `up` reuses the existing containers and keeps
running the old image.

`docker` may be Podman. `podman compose` then hands over to `podman-compose`. Check which one runs when
something fails.

The client configs next to the models point at `localhost:1234`. The compose files give the clients
`--server-host=server` on the command line, and the configs stay as they are. The clients start together with the
server and try to connect for 30 seconds. The command of an image is its `ENTRYPOINT`. `command:` in a compose
file only lists the arguments, and `docker run localhost/ecosim-server:latest --help` works the same way. The
models are mounted from `../../../ecosim-test-common/`. With a wrong path a client fails on a missing model, not
on the mount.

In the `postgres` variant the server writes into the database `sim_control` and the schema `ecosim_example`.
`--database-drop-existing-schema` in the compose file lets the example run again. Without it the server stops
when the schema of an earlier run is still there. `ssl=false` in `server_config.ini` fits the database
container, where TLS is off.

In the `file` variant `type=file` and `directory=/results` in `server_config.ini` make the server write files.
A second run adds its results to the files that are already there. Delete `file/results` before the next run.
