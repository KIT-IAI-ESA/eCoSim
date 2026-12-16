START_VALUES_TEXT = """## Start values

The `preferences.ini` of an FMU client can set variables of the FMU with the key `start_values` in the
`[fmu]` section, for example parameters. The FMU does not have to be exported again. The client sets the
values before the FMU initializes:

```ini
[fmu]
fmu_file = [house.fmu]
start_values =
    U_wall = 0.3
    zon5R1C.capMas.T = 291.15
```

- Each start value is a line `name = value` that is indented below `start_values =`. The client stops for a
  line without the indent, because it would be read as another key of `[fmu]`.
- The name is the name of the variable in the FMU, in the same case, so `Q_HumApp.k` and `q_HumApp.k` are
  two start values. From 0.1.2 on, `ecosim parameters house.fmu` lists the names. The value is in the unit of the FMU. A
  comment goes on its own line.
- A variable can be set if it is a parameter, an input that is not in the `.fmc` file, or has
  `initial="exact"` or `"approx"` in `modelDescription.xml`.
- `ecosim-client-fmu-v2` takes Real, Integer and Boolean variables. `ecosim-client-fmu-v3` takes Float32,
  Float64, the Int and UInt types and Boolean, but no arrays. A Boolean is `true`, `false`, `yes` or `no`.
- The client stops at start-up for a name the FMU does not have, a variable that cannot be set, a value
  of the wrong type, a name that is there twice and a line without `=`. `--validate-fmu-file-only` reports
  the same.
- The client stops for an ini file with a `[start_values]` section and says how to write the start values in `[fmu]`.
- A value outside `min` and `max` of the FMU gets a warning at start-up and is set anyway. If the FMU does
  not accept it, the run fails at the start.
- The values the FMU gets are listed under `Start values` in the `CLIENT CONFIG` block at start-up.
- A restore with `--restore-simulation-run` needs the start values of the aborted run.
- The MATLAB, Pyro5 and Python clients do not read start values.

With `--add`, `ecosim parameters` writes the variables it lists into `start_values` of a simulator folder, each with
the start value of the FMU. Then you only change the values:

```shell
ecosim parameters building/modules/house wall --add
```

```text
Name    Type  Unit      Start  Description
A_wall  Real  m2        141.2  Building total wall area [m2]
U_wall  Real  W/(m2.K)  1.2    U-value of wall [W/(m2*K)]

Shown: 2 of 964 variables that can get a start value.
Added the start value of the FMU for 2 variables to building/modules/house/preferences.ini. Change them there.
```

`building/modules/house/preferences.ini` then ends with:

```ini
start_values =
    # Remove the # to give the walls a U-value of 0.3 W/(m2.K) instead of the 1.2 in the FMU
    # U_wall = 0.3
    A_wall = 141.2
    U_wall = 1.2
```

All other lines of the file stay as they are. A variable that already has a line is not added again, and the
output names it. An input of the `.fmc` file and a variable without a start value in the FMU are left out, and the
output names them too. An ini file without `start_values` gets the key at the end of `[fmu]`.
"""
