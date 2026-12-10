---
title: Glossary
description: What the words of eCoSim mean, from FMU to logical delay.
---

# Glossary

## FMI

The Functional Mock-up Interface, a [standard](https://fmi-standard.org/) for exchanging simulation models between
tools. eCoSim runs models of FMI 2.0 and FMI 3.0.

## FMU

A Functional Mock-up Unit. It is one model as an `.fmu` file, exported from a modelling tool for FMI. The file
holds a description of the variables of the model and a binary for each system it runs on. eCoSim needs an FMU that
was exported for co-simulation.

## `.fmc` file

A JSON file with the interfaces of one model, its inputs and its outputs. Every client reads one. `fmc_file` in the
[client config](configuration-files.md#all-clients) names it. `ecosim new` writes it from the FMU.
[Interface files](configuration-files.md#interface-files) shows what is in it.

## Model

What a client runs: an FMU, a Python class, MATLAB scripts or a Pyro5 object. Its name is `model_name` in the client
config and `model` in [`simulation.json`](configuration-files.md#simulation-config).

## Simulator

One model in a simulation, with a name of its own. The name is `simulator_name` in the client config and `name` in
`simulation.json`. The results are stored under it. Two simulators can run the same model. In the examples and
after `ecosim new` a simulator has the name of its model, so there the two words mean the same thing.

## Module

Another word for simulator. It shows up in names only: the `modules` folder has one folder per simulator, and the
results of a simulator are stored as `module_<simulator>`. A Python module, like `room` in `model = room:Room`, is
something else.

## Client

The program that runs one model and talks to the server, for example `ecosim-client-fmu-v2`. A run has one client
per simulator. Messages and logs name a client `<model>#<simulator>`, like `house#house`.

## Server

The program `ecosim-server`. A run has one server. In every step it sends each client its inputs, gets its outputs
and stores them. Clients never talk to each other. Every value goes through the server.

## Interface

An input or an output of a model. Its name is the name in the model, for an FMU the name of the variable.
`simulation.json` connects each input to one output. An output can go to several inputs.

## Step and step size

A run goes in steps. In each step every model moves forward by the same simulated time, the step size, for example
15 minutes. The step size is `setup.delta_t` in `simulation.json` in milliseconds, or `--step-size`. How many steps
a run has comes from `setup.steps`, `--steps` or `--duration`.

## Logical delay

A connection that hands the value of an output to an input one or more steps later. Models that need each other's
values in the same step form a loop, and a logical delay breaks it. See
[Logical delays](configuration-files.md#logical-delays).

## ESP

Short for eCoSimPy. It is part of names in the code and in the logs, like `ESPChannelConnector`.
