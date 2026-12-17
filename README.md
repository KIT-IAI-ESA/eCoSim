<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme-images/wordmark-dark.png">
  <img alt="eCoSim" src="docs/readme-images/wordmark-light.png" width="320">
</picture>

**A co-simulation framework for energy systems.**

[![tests](https://img.shields.io/github/actions/workflow/status/eASiMOV/eCoSim/tests.yml?branch=main&label=tests&style=flat)](https://github.com/eASiMOV/eCoSim/actions/workflows/tests.yml?query=branch%3Amain)
[![docs](https://img.shields.io/github/actions/workflow/status/eASiMOV/eCoSim/docs.yml?branch=main&label=docs&style=flat)](https://ecosim.easimov.com/docs)
[![licence](https://img.shields.io/badge/licence-Apache%202.0-00876c?style=flat)](LICENSE)
[![python](https://img.shields.io/badge/python-3.12%20%7C%203.14-00876c?style=flat)](https://ecosim.easimov.com/docs/getting-started/installation)
[![PyPI](https://img.shields.io/pypi/v/ecosim?label=PyPI&color=00876c&style=flat)](https://pypi.org/project/ecosim/)

[Documentation](https://ecosim.easimov.com/docs) · [Quick start](#quick-start) · [Examples](examples) · [Citing](#contributing-citing-and-licence)

</div>

eCoSim runs several simulation models together as one simulation, for example a house, its heating
and the weather. In every step it passes the outputs of each model on to the models that need them.

<img alt="The commands of the quick start in a terminal" src="docs/readme-images/quick-start.svg" width="100%">

This is the [quick start](#quick-start) in a terminal, with the waits cut short and only the house in the results.

Your models can be FMUs (FMI 2.0 or 3.0), MATLAB scripts or
[Python code](https://ecosim.easimov.com/docs/guides/python-client). The results go into files or into
PostgreSQL. The [HPC guide](https://ecosim.easimov.com/docs/guides/hpc-cluster) shows how to run a simulation on a
cluster.

```mermaid
---
config:
  look: classic
  flowchart:
    rankSpacing: 30
  themeVariables:
    lineColor: "#00876c"
---
flowchart TB
    fmu2(["FMI 2.0"]) <--> server(("eCoSim"))
    fmu3(["FMI 3.0"]) <--> server
    server <--> matlab(["MATLAB"])
    matlab ~~~ results[("Results")]
    server --> results
    server <--> python(["Python"])
    python ~~~ results
    classDef accent fill:#00876c,stroke:#00876c,color:#ffffff,font-size:18px,font-weight:bold
    classDef plain fill:transparent,stroke:#00876c
    class server accent
    class fmu2,fmu3,matlab,python,results plain
    linkStyle 0,1,2,4,5 stroke-width:2px
```

## Quick start

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). If you do not have Python 3.12 or newer, uv
downloads it for you. The building example runs on Windows and on newer Linux, such as Ubuntu 22.04, Debian 12 or RHEL 9.
It does not run on macOS yet, because its FMUs have no binary for it.

Install the `ecosim` command and run the building example. It has three models, runs 100 steps and needs no
database:

```shell
uv tool install ecosim
ecosim example building
ecosim check building
ecosim run building --steps 100
ecosim results building
```

The results and the logs end up in `building/results`. Without uv, `pip install ecosim` in a virtual environment
with Python 3.12 or newer brings the same command. The [documentation](https://ecosim.easimov.com/docs) starts with a
[quick start](https://ecosim.easimov.com/docs/getting-started/quick-start) that explains each step and shows how
to use your own FMUs.

## Contributing, citing and licence

Questions, bug reports and pull requests are welcome, [Contributing](CONTRIBUTING.md) says how. To cite eCoSim, use
[CITATION.cff](CITATION.cff) or "Cite this repository" on the GitHub page. eCoSim is released under the
[Apache License 2.0](LICENSE).

eCoSim is part of [eASiMOV](https://easimov.cloud.iai.kit.edu). It is a project of the
[Energy System Analysis](https://www.iai.kit.edu/english/groups_4104.php) research group at the
[Institute for Automation and Applied Informatics (IAI)](https://www.iai.kit.edu/english/index.php)
of the [Karlsruhe Institute of Technology (KIT)](https://www.kit.edu/english/index.php).
