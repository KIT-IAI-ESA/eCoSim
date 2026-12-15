---
title: A house with four FMUs
description: Connect four FMUs whose names do not all match and break the loop they form.
---

# A house with four FMUs

Read this page when `ecosim new` does not connect all inputs of your FMUs or stops at a loop. The example shows both
with four FMUs: a house, its weather, and a heater and a ventilation system that control the room temperature. The
FMUs are in the repository, so you need a [clone](installation.md#from-the-source). Run the commands in `examples`.

The house and the weather model are based on a model of the
[IDEAS crash course](https://github.com/open-ideas/__CrashCourse__) and are built with the
[IDEAS library](https://github.com/open-ideas/IDEAS). The heating and the ventilation control are Simulink models.
The same four models were used in the paper
[Privacy Protection in Collaborative Geographically Distributed Co-Simulation of Multimodal Energy Systems](https://doi.org/10.1145/3632775.3661990)
(e-Energy '24).

## Names that do not match

The house FMU spells two names wrong, so you see the suggestions. The FMUs are in
`ecosim-test-common/ecosim_test_common/resources/fmu_v2/models/house/linux`. On Windows, use the `windows` folder
next to it:

```shell
uv run ecosim new house_simulation ../ecosim-test-common/ecosim_test_common/resources/fmu_v2/models/house/linux --step-size 1min --steps 200
```

```text
Wrote house_simulation: 4 simulators, 2 connections, no problems.
200 steps of 1 min, from 2024-01-01 00:00 to 2024-01-01 03:20 UTC.
The start date 2024-01-01 is the default. Choose another with --start-date.
  heating      FMI 2.0  house_simulation/modules/heating      0 inputs    1 output
  house        FMI 2.0  house_simulation/modules/house        2 inputs    1 output
  ventilation  FMI 2.0  house_simulation/modules/ventilation  0 inputs   2 outputs
  weather      FMI 2.0  house_simulation/modules/weather      0 inputs  26 outputs
Connections:
  house <- weather, 1 connection
    T_out  <-  T_out
  house <- ventilation, 1 connection
    ventilation_pressure_control_signal  <-  ventilation_pressure_control_signal
Not connected. These inputs keep the start value of their FMU:
  heating.T_room: no output of another model has this name.
  house.dir_sol_iradiance: no output of another model has this name. Did you mean weather.dir_sol_irradiance? Then add --connect house.dir_sol_iradiance=weather.dir_sol_irradiance
  house.heating_heatExchanger_control_signal: no output of another model has this name.
  house.vetnilation_valve_control_signal: no output of another model has this name. Did you mean ventilation.ventilation_valve_control_signal? Then add --connect house.vetnilation_valve_control_signal=ventilation.ventilation_valve_control_signal
  ventilation.T_room: no output of another model has this name.
After a change, check it with: uv run ecosim check house_simulation
Run it with: uv run ecosim run house_simulation
```

The table counts only the connected inputs.

## Connect the rest and break the loop

Add `--connect` for the five inputs under `Not connected`. With all five connections the house and its two
controllers form a loop, because the house needs the signals of the controllers and the controllers need the room
temperature of the house. The two `--logical-delay` options break the loop, as
[Other names and loops](your-own-models.md#other-names-and-loops) explains.

Delete the `house_simulation` folder of the first command, then run this one. In PowerShell end each line with
`` ` `` in place of `\`:

```shell
uv run ecosim new house_simulation ../ecosim-test-common/ecosim_test_common/resources/fmu_v2/models/house/linux --step-size 1min --steps 200 \
    --connect house.dir_sol_iradiance=weather.dir_sol_irradiance \
    --connect house.heating_heatExchanger_control_signal=heating.heating_control_signal \
    --connect house.vetnilation_valve_control_signal=ventilation.ventilation_valve_control_signal \
    --connect heating.T_room=house.room_temperature --connect ventilation.T_room=house.room_temperature \
    --logical-delay heating.T_room=293.15 --logical-delay ventilation.T_room=293.15
```

The list shows each delayed input with its start value:

```text
  heating <- house, 1 connection
    T_room  <-  room_temperature   (given with --connect, one step later, starts at 293.15)
  ...
  ventilation <- house, 1 connection
    T_room  <-  room_temperature   (given with --connect, one step later, starts at 293.15)
```

Choose the start value yourself, because without `=293.15` the controllers would start at 0 K, the value in their
FMUs.

Without the two `--logical-delay` options, `ecosim new` stops with:

```text
ecosim new: error: heating, house and ventilation form a loop:
  heating.T_room  <-  house.room_temperature
  house.ventilation_pressure_control_signal  <-  ventilation.ventilation_pressure_control_signal
  house.heating_heatExchanger_control_signal  <-  heating.heating_control_signal
  house.vetnilation_valve_control_signal  <-  ventilation.ventilation_valve_control_signal
  ventilation.T_room  <-  house.room_temperature
Break the loop with a logical delay, for example:
  --logical-delay heating.T_room --logical-delay ventilation.T_room
(run with --debug for the full traceback)
```
