# Building example

A house, its weather and the people in it, as three FMI 2.0 models. In every step of 15 minutes `weather`
and `occupancy` give their values to `house`.

Run it from the folder that contains `building`. The results are written as files, so no database is needed:

```shell
ecosim run building --steps 100
ecosim results building
```

The [quick start](https://ecosim.easimov.com/docs/getting-started/quick-start) explains each step. In a clone the
folder is `examples`, and the commands start with `uv run`.

## Start the server and the clients by hand, with PostgreSQL

`run-server.sh` and `run-clients.sh` in this folder start the server and the three clients without `ecosim run`.
They run 100 steps of 15 minutes and store the results in PostgreSQL.

You need a PostgreSQL server and Linux, because the models have no macOS binaries and the scripts need bash. The
scripts call `ecosim-server` and `ecosim-client-fmu-v2`. An install of `ecosim` with pip has both, and with uv you
get them with `uv tool install ecosim-server` and `uv tool install ecosim-client-fmu-v2`. In a clone the scripts
take them from the `examples` project.

### 1. Start the server

In this folder:

```shell
PGPASSWORD=<password> ./run-server.sh --database-host localhost --database-user postgres
```

In a clone the first run creates the environment, which takes a moment. Then the server waits for the clients.

Instead of passing the host and the user, you can write them into the `[database]` section of
`server/preferences.ini`.

Each start of `run-server.sh` deletes the schema `temp_schema` in `sim_control`, so the results of the last run are
gone. Start it with `--restore-simulation-run` to keep them.

If the server stops because of the `SQL_ASCII` encoding, create the database as
[Run a simulation](https://ecosim.easimov.com/docs/guides/run-a-simulation#store-the-results-in-postgresql) shows.

### 2. Start the clients

In a second terminal, in the same folder:

```shell
./run-clients.sh
```

The clients retry connecting for 30 seconds. When the simulation is finished, the server and the
clients exit.

### 3. Look at the results

```shell
psql --host localhost --username postgres --dbname sim_control
```

```sql
\dt temp_schema.*
SELECT timestamp, o_t_indoor FROM temp_schema.module_house ORDER BY timestamp LIMIT 5;
```

`module_house`, `module_occupancy` and `module_weather` have one row per step, and `simulation_state`
says `finished`.

### Options

Both scripts pass extra arguments on, `run-clients.sh` to each of the three clients:

| Purpose | Server | Clients |
| --- | --- | --- |
| Another server port, the default is 1234 | `--port 1235` | `--server-port 1235` |
| More logs | `--debug` | `--debug` |
| Fewer steps | `--steps 10` | |
| Another database port, the default is 5432 | `--database-port 5433` | |
| Another schema, also dropped if it exists | `--database-schema my_run` | |

To run without PostgreSQL, write the results as files instead:
`./run-server.sh --database-type file --results-directory results/manual`

All options are in the [command-line reference](https://ecosim.easimov.com/docs/reference/command-line).
