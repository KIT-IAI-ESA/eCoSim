---
title: Installation
description: Requirements, and how to get eCoSim from source.
---

# Installation

## Requirements

- Linux, Windows or macOS. An FMU needs a binary for the system it runs on. The FMUs of the examples have one for
  Linux and Windows only, so the quick start does not run on macOS yet.
- Python 3.12 or newer. The MATLAB client needs exactly Python 3.12.
- [uv](https://docs.astral.sh/uv/)
- PostgreSQL, only if the results should go into a database, see the
  [`[database]` section of the server config](../reference/configuration-files.md#server) for options
- Docker, only for the [Docker guide](../guides/docker.md)

## Get the source

```shell
git clone https://github.com/KIT-IAI-ESA/ecosim.git
cd ecosim
```

eCoSim runs from the clone. There is no install step. Every package folder is a uv project. The first `uv run`
in a folder creates its environment. The [quick start](quick-start.md) works this way in `examples`.

`uv run` also installs the `dev` group of that folder, which holds the test tools. Add `--no-dev` to
leave them out.

## Packages

Start with `ecosim-cli`. It has the `ecosim` command and installs the server, both FMU clients and the Python
client. A local run needs nothing else. Its extras add the Pyro5 client, `ecosim-cli[pyro5]`, and pandas for the
results, `ecosim-cli[pandas]`. The MATLAB client needs Python 3.12 and the MATLAB engine, see the
[MATLAB client](../guides/matlab-client.md).

The server and each client are packages of their own, with a command of the same name, like `ecosim-server`.
[Architecture](../development/architecture.md#subprojects) lists the packages and the
[command-line reference](../reference/command-line.md) the options of every command.

`ecosim-hpc` installs the server, both FMU clients and the Python client. The MATLAB and the Pyro5 client are its
extras, `ecosim-hpc[matlab]` and `ecosim-hpc[pyro5]`.

`examples/` is a uv project that installs `ecosim-cli` (with the `ecosim` command), the server, the clients
and `ecosim-hpc` together. The examples use it. To have the `ecosim` command in every folder, install `ecosim-cli`
from the clone as a uv tool:

```shell
uv tool install --editable ./ecosim-cli
# or with both extras
uv tool install --editable "./ecosim-cli[pyro5,pandas]"
```

To work on eCoSim itself, see [Project setup](../development/project-setup.md).

## Network

The server and the clients talk without a login and without encryption, so anyone who can reach the
server port can join a run. By default the server only listens on `localhost`. When you set another
host, run eCoSim only in a network you trust, for example inside a cluster job or behind a firewall.
The [security policy](https://github.com/KIT-IAI-ESA/eCoSim/blob/main/SECURITY.md) says how to report
a security problem.
