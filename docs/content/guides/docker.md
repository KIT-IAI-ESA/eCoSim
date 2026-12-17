---
title: Docker
description: Run a simulation with the server and the clients in containers.
---

# Docker

Use Docker to run a simulation without Python and uv on your machine, or to try PostgreSQL without installing it.
You need Docker or Podman. The eCoSim images come from `ghcr.io/easimov`, so there is nothing to build. You can
run the whole simulation in one container, or the server and every client in a container of its own.

## One container

The `ecosim` image holds the `ecosim` command with the server, both FMU clients and the Python client. It runs a
simulation folder like `ecosim run` does on your machine. Without Python, get the building example as
[building.zip](https://github.com/eASiMOV/eCoSim/releases/latest/download/building.zip) and unzip it. Run it
from the folder that contains `building` and look at its results:

```shell
docker run --rm --platform linux/amd64 --user "$(id -u):$(id -g)" -v "$PWD/building:/simulation" ghcr.io/easimov/ecosim run /simulation --steps 100
docker run --rm --platform linux/amd64 --user "$(id -u):$(id -g)" -v "$PWD/building:/simulation" ghcr.io/easimov/ecosim results /simulation
```

`-v` puts the simulation folder into the container, and the results are written into it. With `--user` the result
files belong to you and not to root. The images are made for `linux/amd64` only, so an ARM machine, like a newer Mac,
needs the `--platform`. To write the results to a CSV file, give a path in `/simulation`, like
`--csv /simulation/results.csv`. The FMUs need a Linux binary. A MATLAB model cannot run this way, because MATLAB
needs its licence and no image has it inside.

## One container per program

The example runs the *house* simulation with one server and four FMI 2.0 clients in containers:

```mermaid
flowchart LR
  weather -- "T_out, dir_sol_irradiance" --> house
  house -- room_temperature --> heating
  house -- room_temperature --> ventilation
  heating -- control signal --> house
  ventilation -- control signals --> house
```

The models come from `ecosim-test-common`: `ecosim_test_common/resources/fmu_v2/models/house/linux`. They are the
four models of [A house model with four FMUs](../getting-started/house-with-four-fmus.md), which says where they come
from.

The example comes in two variants that differ only in where the server stores its results:

| Variant | Results are stored in | Directory |
| --- | --- | --- |
| `postgres` | a PostgreSQL container | `postgres/` |
| `file` | files on the host, no database needed | `file/` |

Each directory has a `compose.yaml` with the server and the four clients, and the config files of the server in
`config/`. `simulation.json` is the same in both.

The files are in the repository, so clone it first. All commands below run in `examples/docker/`, and the first run
downloads the images:

```shell
git clone https://github.com/eASiMOV/ecosim.git
cd ecosim/examples/docker
```

If you changed the code, `./build-and-run.sh` builds the images from your clone and runs the `file` variant with
them, and `./build-and-run.sh postgres` runs the `postgres` variant. The script needs bash, so on Windows use WSL.
[Container images](../development/developing.md#container-images) says how the images are made.

## Variant: postgres

```shell
docker compose --file postgres/compose.yaml up --abort-on-container-exit
```

The run takes a few seconds. At the end the server prints `SIMULATION FINISHED` with the number of steps and where
the results are, and every container exits with code 0.

### Check the results

The database container stays after the run, so you can query the results:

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

This is the same run without a database.

### Check the results

The results are in `file/results` on the host:

```shell
ls file/results
head -n 1 file/results/module_house.jsonl
cat file/results/simulation_state.jsonl
```

Each simulator has a `module_*.jsonl` file with one line per step, so 60 lines for `--steps=60`.
`simulation_state.jsonl` ends with `{"state": "Finished"}`, and `server_time_measurement.jsonl` has the times that
the server prints as `SERVER MEASUREMENT`. The folder also has a copy of the run's `simulation.json`.
[What a run stores](results.md#what-a-run-stores) shows what is in a line.

With the `ecosim` command on the host, `ecosim results file/results` shows the results as a table.

### Clean up

Delete `file/results` before the next run, or its results are added to the same files:

```shell
docker compose --file file/compose.yaml down
rm -rf file/results
```

The server container runs as root. With a rootful Docker daemon the files belong to root, so remove them with
`sudo rm -rf file/results`. Rootless Podman gives them to your user.

## More about the example

The FMUs are built for x86-64. Every service sets `platform: linux/amd64`, so an arm64 host runs the images under
emulation.

After you rebuild an image, run `docker compose down` before `up`, because `up` reuses the existing containers with
the old image.

`docker` may be Podman, and `podman compose` then hands over to `podman-compose`, so check which one runs when
something fails.

The database is a plain PostgreSQL, because the server needs no extension. To use another image built on the
official `postgres` image, for example TimescaleDB, set `ECOSIM_DB_IMAGE`:

```shell
ECOSIM_DB_IMAGE=timescale/timescaledb:latest-pg17 docker compose --file postgres/compose.yaml up --abort-on-container-exit
```

Before you switch images, run `docker compose --file postgres/compose.yaml down`. Otherwise `up` keeps the old `db`
container.

[examples/docker/README.md](https://github.com/eASiMOV/eCoSim/blob/main/examples/docker/README.md) explains
how the compose files are set up, for when you change them.
