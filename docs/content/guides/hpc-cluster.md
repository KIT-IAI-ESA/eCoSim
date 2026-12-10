---
title: HPC cluster
description: Run one simulation on a SLURM cluster with MPI and Dask.
---

# HPC cluster

`ecosim-hpc` runs one simulation on a cluster. MPI and Dask spread its clients over the nodes. The example
`examples/building_hpc` is the building simulation with a job script for SLURM, the cluster's queuing system.

## You need

- a cluster with SLURM, conda and Open MPI. On bwUniCluster conda and Open MPI are modules
- git and internet access on the login node, for the clone and the packages

`cluster-setup.sh` installs the rest in step 3: Python 3.13, uv, PostgreSQL and the eCoSim packages.

## Set up and run

The commands are for bwUniCluster. [On another cluster](#on-another-cluster) says what to swap.

1. Clone eCoSim into your home directory. `ECOSIM_DIR` in the scripts points at `$HOME/ecosim`:

   ```shell
   cd ~
   git clone https://github.com/KIT-IAI-ESA/ecosim.git
   ```

2. Create a workspace for the simulation and link it into your home directory:

   ```shell
   ws_allocate building_test 30   # a workspace for 30 days
   mkdir workspaces
   ws_register workspaces
   cd workspaces/pfs7wor9/<user>-building_test
   ```

   `<user>` is your cluster user name. For KIT users this is `ka_<KIT_ID>`.
3. Copy the example into the workspace and set up the environments. The setup only needs to run once:

   ```shell
   cp -r ~/ecosim/examples/building_hpc .
   cd building_hpc
   bash cluster-setup.sh
   ```

4. Activate the environments and check the simulation, still on the login node:

   ```shell
   module load devel/miniforge/25.3.1-python-3.12
   conda activate eCoSim
   source ~/ecosim/examples/.venv/bin/activate
   uv run ecosim check . --database-type postgres --steps 100
   ```

   The check lists every problem in the config files, the simulator folders and the start values, see
   [Run a simulation](run-a-simulation.md#check-the-simulation). Without it, a typo in a start value stops the
   job only after it has waited in the queue.
5. Submit the job: `sbatch -p <partition> cluster-run-hpc.sh`. For this short test, the partitions `dev_cpu`
   or `dev_cpu_il` are a good choice.

## What the job prints

The job writes its output to the SLURM file `slurm-<job id>.out` next to the scripts. At the end the server
prints SIMULATION FINISHED or SIMULATION FAILED with the steps, the simulated period and where the results
are. The job script passes `--debug`. That makes the file long. `grep -v ' - DEBUG - ' slurm-<job id>.out`
leaves out the debug messages.

## Look at the results

After the run, the PostgreSQL database `sim_control` is in the directory `test` next to the scripts. Its
password is in `test.pgpass` and its tables are in the schema `temp_schema`. `--database-drop-existing-schema`
in the script makes the next run replace them. `ecosim results` shows every output and writes the values to
`results.csv`, see [Read the results](results.md). In `building_hpc`, after the first three lines of step 4:

```shell
export PGPASSFILE="$PWD/test.pgpass"
pg_ctl start -D test -l test/logfile -o "-F -p 5432"
uv run ecosim results --server-config server/preferences.ini --simulation-config server/simulation.json \
    --database-schema temp_schema --csv results.csv
psql -d sim_control
# for your own queries: \dt temp_schema.* lists the tables, \q leaves psql
pg_ctl stop -D test
```

## On another cluster

The steps stay the same. Swap what is bwUniCluster only:

| bwUniCluster | Another cluster |
| --- | --- |
| `ws_allocate`, `ws_register` and the path in `workspaces/` | a folder that every node of the job can read and write |
| the `module load` lines in step 4, `cluster-setup.sh` and `cluster-run-hpc.sh` | the modules of your cluster for conda and Open MPI |
| the partitions `dev_cpu` and `dev_cpu_il` | a partition of your cluster |

The PostgreSQL part stays. The job script starts its own server from the conda environment. A run also works
without the job script and PostgreSQL. On a machine with `mpirun`, in `examples/building_hpc` of the clone:

```shell
mpirun -np 4 uv run ecosim-hpc \
  --server-config server/preferences.ini --simulation-config server/simulation.json \
  --simulator-dir modules/ --steps 100 --database-type file
```

`-np 4` starts the scheduler, the server and 2 workers. The results go to `simulation_results/` as files. In
a folder outside the clone, first activate the environment of `examples` with the `source` line of step 4.

## Your own simulation

Put your simulation folder into the workspace, with `server/` and `modules/` as in
[Run a simulation](run-a-simulation.md). Copy `cluster-run-hpc.sh` into it and submit the job there. The paths
in the script are relative to the folder.

- An FMU needs a binary for Linux. The check of step 4 reports an FMU without one.
- A MATLAB or Pyro5 model needs an extra of `ecosim-hpc`: `ecosim-hpc[matlab]` or `ecosim-hpc[pyro5]`. The
  `examples` project installs both. Without the extra, the job stops with an error that names it.
- A Python model needs its packages in the job's environment, see [Python client](python-client.md#on-an-hpc-cluster).
- The job script stores the results in PostgreSQL. For that, your `server/preferences.ini` needs the
  `[database]` section of `building_hpc/server/preferences.ini`.

For more clients or a longer run, raise these numbers in `cluster-run-hpc.sh`:

- `#SBATCH --ntasks=4` is the number of ranks: the scheduler, the server and 2 workers. With more workers,
  fewer clients share one.
- `#SBATCH --time=1` is the time limit in minutes, `#SBATCH --mem=2GB` the memory per node.
- `--steps 100` in the `mpirun` line is the number of steps.

## Try it on your own computer

`local-run-hpc.sh` runs the example with `ecosim-hpc` on one machine, without SLURM, MPI and PostgreSQL. It
starts a Dask scheduler and 2 workers, runs `ecosim-hpc --interactive` against them and stops them again. In
`examples/building_hpc` of a clone:

```shell
./local-run-hpc.sh --steps 10
```

The arguments go to `ecosim-hpc`, the default is 100 steps. `DASK_WORKERS=4 ./local-run-hpc.sh` starts
4 workers. The results go to `simulation_results/`, the logs of Dask to `dask-scheduler.log` and
`dask-workers.log`. Delete `simulation_results/` before the next run, or its results are added to the same
files. The script needs bash, so on Windows run it in WSL.

## Pyro5 simulators

The Dask scheduler places a Pyro5 client on any worker, so on any node of the job. `pyro_host` in the
simulator's `preferences.ini` has to be a host name or IP address that every node can reach, not `localhost`
or `127.0.0.1`. The process with the Pyro object has to run before the job starts. eCoSim does not start it.
[Pyro5 client](pyro5-client.md#reach-the-pyro-object) shows how to start the daemon on that address.

## What runs where

Dask-MPI turns the MPI ranks of the job into a Dask cluster. Every rank from 2 on is a worker:

```mermaid
flowchart LR
  server["rank 1: server"] <--> scheduler["rank 0: Dask scheduler"]
  scheduler <--> worker2["rank 2: worker with clients"]
  scheduler <--> worker3["rank 3: worker with clients"]
```

Rank 1 gives the scheduler one task per client, and the scheduler puts it on a worker. The messages between
the server and the clients go through the scheduler. Without `--interactive`, `ecosim-hpc` needs `mpirun` and
at least 3 ranks. Started without `mpirun` it stops with an error. `cluster-run.sh` is the same job without
`mpirun` and Dask. It starts one process per client and writes their output to `log_client1` to `log_client3`.

By default Dask uses the network with the default route, and every worker has 1 thread. Two
[options](../reference/command-line.md#hpc) in the `mpirun` line change that. `--network-interface ib0` uses
this network interface, for example InfiniBand. The job stops right away if a node does not have it.
`--threads-per-worker 4` gives every worker 4 threads. They share one core unless you change `--bind-to core`
in the script. The [HPC cheat sheet](../development/tech/hpc-cheat-sheet.md) has more on `--interactive`.
