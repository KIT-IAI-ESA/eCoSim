---
title: Run a simulation
description: Check a simulation and run it on your computer with one command.
---

# Run a simulation

`ecosim run` runs a simulation on your own computer and starts the server and every client for you. It needs a
simulation folder with the config files of the server and one folder per simulator:

```text
building/
  server/
    simulation.json    the simulators, their connections, the step size and the start date
    preferences.ini    the server config
  modules/
    house/             the client config, the .fmc file and the model of one simulator
    occupancy/
    weather/
  results/             one folder per run of ecosim run
```

The building example has this layout. `ecosim example building` downloads it, and the commands below run in the
folder that contains `building`. An older simulation with `Modules/` in place of `modules/` works too. For another
layout, pass the files with `--simulation-config`, `--server-config` and `--simulator-dir`.

## Check the simulation

```shell
ecosim check building
```

`ecosim check` reads the simulation like a run does, but does not run it. It lists every problem with its file and
suggests the closest name for a typo:

```text
Checked building: 2 simulators, 1 problem.
  occupancy  FMI 2.0  building/modules/occupancy  0 inputs   7 outputs
  weather    FMI 2.0  building/modules/weather    0 inputs  11 outputs
Problems:
  building/modules/house/preferences.ini: simulator_name is 'hous', but building/server/simulation.json has no simulator 'hous'. Did you mean house?
Fix it and run the check again: ecosim check building
```

A problem stops the run, but a warning, like an unknown key, is only printed. Give `ecosim check` the same options as
the run, like `--steps` or `--database-type postgres`, to check exactly that run.

## Run it

```shell
ecosim run building --steps 100
```

```text
Checked building: 3 simulators, no problems.
Run 2026-11-14_12-59-25: 100 steps of 15 min, from 2023-01-01 00:00 to 2023-01-02 01:00 UTC.
Started the server and 3 clients. Logs: building/results/2026-11-14_12-59-25/logs
Finished after 2.5 s. Results: files in building/results/2026-11-14_12-59-25
Read them with: ecosim results building
```

`ecosim run` checks the simulation, picks a free port and starts the server and one client per simulator. Set the
length with `--steps 100` or `--duration 365d`. Without either, the run takes `steps` from `simulation.json`. For
another step size, add `--step-size 15min`. It overrides `setup.delta_t` in `simulation.json`.

A longer run shows a progress line from time to time. This one is from a run with `--duration 30d`:

```text
Step 1,574 of 2,880 (54 %), simulated 2023-01-17 09:30, 157 steps/s, about 8.3 s left
```

In a terminal the progress is a bar on one line, and `NO_COLOR=1` in the environment turns the bar and the colours
off. A pipe or a file always gets the plain lines shown here.

## Stop and continue a run

Ctrl-C stops the server and every client. A second Ctrl-C a few seconds later kills them. The last line shows how
to continue the run:

```text
Stopping the run. Press Ctrl-C again to kill it.
Stopped after 2.5 s. The results so far: files in building/results/2026-11-14_13-00-29
Continue the run with: ecosim run building --steps 20000 --restore-simulation-run
```

`--restore-simulation-run` continues the newest run in `results/`, or the run in the `--results` folder. Do not
change the config files before you continue.

When the server or a client fails, `ecosim run` stops the others and shows why.
[Troubleshooting](troubleshooting.md#a-client-does-not-connect-or-the-run-stops) shows how to read the message. The
[exit codes](../reference/command-line.md#exit-codes) are in the command-line reference.

## The run folder

Each run gets its own folder in `results/` of the simulation, named after its start time. To put it somewhere
else, use `--results FOLDER`.

| In the run folder | Content |
| --- | --- |
| `module_<simulator>.jsonl` | the outputs of a simulator and the inputs it got, one line per step |
| `simulation_state.jsonl` | the states of the run, ending with `{"state": "Finished"}` |
| `server_time_measurement.jsonl` | how long the server took |
| `simulation.json` | a copy of the simulation config of the run |
| `logs/server.log`, `logs/<model>#<simulator>.log` | the output of the server and of each client |

The warnings of a model, like those of the house FMU in its first step, are only in its log. `--debug` adds the
debug messages, and [Where the logs are](troubleshooting.md#where-the-logs-are-and-what-to-send) tells you what to
look for.

## Which client runs a model

The files in a simulator folder decide which client runs it. A `model` key in the `[python]` section of the client
config wins over any file. Without it, the folder may hold only one kind of model file, and only one FMU.

| In the simulator folder | Client |
| --- | --- |
| `model` in `[python]` of the client config | Python client |
| an `.fmu` file | FMI 2.0 or FMI 3.0 client |
| `.m` files | MATLAB client |
| a `.py` file | Pyro5 client |

`ecosim run` starts all of these clients, but some models need more. A Python model needs the packages it imports,
as the [Python client](python-client.md#run-it) guide shows. A MATLAB model needs the MATLAB engine, which the
[MATLAB client](matlab-client.md#install-and-run) guide sets up. A Pyro5 model needs the extra `ecosim[pyro5]`,
and you start its [Pyro object](pyro5-client.md#reach-the-pyro-object) yourself before the run.

## Store the results in PostgreSQL

To store the results in PostgreSQL, add `--database-type postgres`. The server then takes its settings from the
[`[database]` section](../reference/configuration-files.md#server) of the server config, and the run folder only has
the logs and the copy of `simulation.json`.

The building example leaves `server` and `username` in that section empty. Fill in your PostgreSQL server and user
there. For a single run you can give them as `--database-host` and `--database-user` instead. These options and
the others that only `ecosim-server` has go after a `--`. If the user has a password, set it in the environment
variable `PGPASSWORD` or in one of the [other ways](../reference/configuration-files.md#server):

```shell
ecosim run building --steps 100 --database-type postgres -- --database-host localhost
```

The server creates the database on the first run if your PostgreSQL user is allowed to create databases. If not,
create it once by hand.

The server uses the default encoding of the PostgreSQL cluster and stops on `SQL_ASCII`, the default of a cluster
made with the `C` locale. In that case, too, create the database yourself:

```shell
createdb --host localhost --username postgres --encoding UTF8 --template template0 sim_control
```

Each run needs its own schema, and the server stops if the schema is left from an earlier run. Use a new name with
`--database-schema`, or replace the old results with `--database-drop-existing-schema` after the `--`. This run
writes into the new schema `run_2`:

```shell
ecosim run building --steps 100 --database-type postgres --database-schema run_2
```

[Results in PostgreSQL](results.md#results-in-postgresql) shows how to read them.

## Start the server and the clients manually

For a run on several machines, start the server and each client yourself. Each program is a package of its own
with its own command, so a machine only needs what runs on it: `uv tool install ecosim-server` for the server and
`uv tool install ecosim-client-fmu-v2` where an FMU runs, or the same names with `pip install`. Run these lines in
`building`:

```shell
# terminal 1
ecosim-server --server-config server/preferences.ini \
    --simulation-config server/simulation.json --steps 100 \
    --database-type file --results-directory results/manual
# terminal 2
for module in house occupancy weather; do
    ecosim-client-fmu-v2 --config-file "modules/$module/preferences.ini" &
done
wait
```

On Windows, write each command on one line and start each client in its own terminal. Use the line from inside the
loop once each for `house`, `occupancy` and `weather` in place of `$module`.

On several machines, set `ip` and `port` in the `[server]` section of each client config to the address of the
server. The clients try to connect for 30 seconds.

A server started by hand adds its run to the files already in `--results-directory`. `ecosim results` then shows
only the last run and warns, so use a new folder for each run.

`run-server.sh` and `run-clients.sh` in the same folder do the same with the results in PostgreSQL.
