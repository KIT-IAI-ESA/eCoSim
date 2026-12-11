# Building example for an HPC cluster

The guide for this example is part of the documentation:
[HPC cluster](../../docs/content/guides/hpc-cluster.md).

To try `ecosim-hpc` on your own computer, without the cluster, run `./local-run-hpc.sh --steps 10` in this folder.

`cluster-run.sh` is the same job without `mpirun` and Dask. It starts one process per client and writes their output
to `log_client1` to `log_client3`.
