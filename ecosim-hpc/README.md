# ecosim-hpc

`ecosim-hpc` runs the eCoSim server and its clients on a Dask cluster, for example on an HPC cluster with SLURM and dask-mpi.

The command is `ecosim-hpc`, usually started with `mpirun`. `ecosim-hpc --help` lists its options.

It installs the server, both FMU clients and the Python client. The MATLAB and the Pyro5 client are extras:
`pip install "ecosim-hpc[matlab]"`, which needs Python 3.12, and `pip install "ecosim-hpc[pyro5]"`.

See the [HPC cluster guide](https://ecosim.easimov.com/docs/guides/hpc-cluster) of the eCoSim documentation.
