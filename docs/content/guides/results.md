---
title: Read the results
description: Look at the results of a run, write them to a CSV file, or read them in Python.
---

# Read the results

`ecosim results` shows a short summary of a run. With `--csv` it also writes the values of each step to a CSV file.
The commands below run in the folder that contains `building`, after you have run the building example as
[Run a simulation](run-a-simulation.md) shows.

## Look at a run

```shell
ecosim results building
```

```text
Results:     building/results/2026-11-14_15-13-51
Run:         finished, 100 steps of 15 min
Simulated:   2023-01-01 00:00 to 2023-01-02 01:00 UTC
Simulators:  house, occupancy, weather
Columns:     24 outputs, 18 inputs are left out (add --inputs)

Column                                  Unit      Minimum       Mean    Maximum
house.T_indoor                          K          291.14    293.752    295.001
house.Pe_gen                            W               0          0          0
house.Pe_load                           W        -485.435   -426.473   -182.925
...
weather.weatherBus.solZen               rad       1.25799    1.94552    2.68866

Add --csv results.csv to write the table to a file.
```

It shows the newest run. A run that stopped or failed says `stopped or failed` in the `Run` line, since the results
cannot tell which. The inputs are left out, because each one is only a copy of the output it is connected to. Add
`--inputs` to see them too.

The folder can also be a run folder, or any folder with result files, like the one a server started by hand writes.
Without a folder, `ecosim results` reads the current folder.

## Write the results to a CSV file

```shell
ecosim results building --interface house.T_indoor --interface weather.weatherBus.TDryBul --csv temperatures.csv
```

It prints the table and `Wrote 100 rows and 2 columns to temperatures.csv.` The file starts with:

```text
time,house.T_indoor,weather.weatherBus.TDryBul
2023-01-01T00:15:00+00:00,292.2132952042424,271.1328125
2023-01-01T00:30:00+00:00,291.8940263529693,271.12916666666666
```

The file has one row per step. The time is the end of the step, with its offset to UTC. Each column is one output
or input, named like `house.T_indoor`, and an array gets one column per position, like `source.y[0]`.

To pick the columns, give `--interface` as often as you need: one output or input, a whole simulator like `house`,
or an array like `source.y`. Without it the file has every column of the table, and with `--inputs` the inputs too.

`--csv-folder` writes one file per simulator into a folder:

```shell
ecosim results building --csv-folder csv_files
```

```text
...
Wrote 100 rows and 6 columns to csv_files/house.csv.
Wrote 100 rows and 7 columns to csv_files/occupancy.csv.
Wrote 100 rows and 11 columns to csv_files/weather.csv.
```

The files have the format of `--csv`, and `--interface` and `--inputs` pick their columns in the same way. The columns
keep the simulator in their names, like `house.T_indoor`, so the names stay different when you put files together.

To read the file:

- pandas: `pandas.read_csv("temperatures.csv", index_col="time", parse_dates=["time"])`
- MATLAB: `readtable("temperatures.csv", "VariableNamingRule", "preserve")` keeps the dots in the names
- Excel: Data > From Text/CSV

## In Python

With pip, use `python` from the virtual environment of `ecosim`, installed with the extra `[pandas]`. With uv, start
Python with `uv run --with "ecosim-cli[pandas]" python`.

```python
from ecosim_server.results import read_file_results

table = read_file_results("building/results/2026-11-14_15-13-51")  # the run folder that ecosim run printed
table.column_names()                  # ('house.T_indoor', 'house.Pe_gen', ...)
table.simulation_times                # the end of each step, as a datetime with its time zone
table.values("house.T_indoor")        # [292.2132952042424, 291.8940263529693, ...]
frame = table.to_pandas_data_frame()  # a pandas DataFrame with the simulation times as index
```

`read_file_results` takes a folder with result files. For `ecosim run` that is a run folder, not the simulation folder.
It leaves out the inputs unless you pass `include_inputs=True`. `table.select(names=["house"])` keeps the columns
of the house, like `--interface`.

`to_pandas_data_frame()` needs pandas, which the extra `[pandas]` brings, as
[Installation](../getting-started/installation.md#use-ecosim-in-any-folder) shows.

## What a run stores

[The run folder](run-a-simulation.md#the-run-folder) lists the files of a run. If you read them with your own code,
each line of `module_<simulator>.jsonl` is one step as a JSON object. It has the values of the outputs, then the
values of the inputs and the time at the end of the step. An array is a JSON list:

```json
{"values": [{"name": "T_indoor", "value": 292.2132952042424}], "timestamp": "2023-01-01T00:15:00+00:00"}
```

In PostgreSQL a run writes one table `module_<simulator>` per simulator into its schema, and the tables
`simulation_state` and `server_time_measurement`. The table of a simulator has the column `timestamp` and a column
for each output and input, `o_<name>` and `i_<name>`, all in lower case. An output or input that sends an array gets
an extra column with `_json` at the end, which holds its arrays. Older versions made that column for every output and
input, so in their tables it is empty for numbers.

## Results in PostgreSQL

At the end of a run with `--database-type postgres`, `ecosim run` prints the command that reads its results:

```shell
ecosim run building --steps 20 --database-type postgres --database-schema run_2 -- --database-host localhost
```

```text
...
Finished after 2.0 s. Results: PostgreSQL database sim_control on localhost:5432, schema run_2
Read them with: ecosim results --server-config building/server/preferences.ini --simulation-config building/results/2026-11-14_15-16-09/simulation.json --database-type postgres --database-host localhost --database-schema run_2
```

Copy that command. For PostgreSQL you give `ecosim results` the server config instead of a folder. Its `[database]`
section says where the results are, and the `--database` options change single values. Unlike with `ecosim run`,
no `--` goes before them here.

For a server you started by hand, pass its server config and the `--database` options of its run. The password
comes from the server config, `PGPASSWORD` or a password file.

PostgreSQL stores the names in lower case and the times without a time zone. Without `--simulation-config` the
columns are named like `house.t_indoor` and the times are in UTC. With it the times have the time zone of its
`start_date`, like in the result files.

On an HPC cluster the PostgreSQL server of the job has to run while you read, as
[Look at the results](hpc-cluster.md#look-at-the-results) shows.
