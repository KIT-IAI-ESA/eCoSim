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

- Each start value is a line `name = value` that is indented below `start_values =`. A line without the
  indent is not a start value: it is read as another key of `[fmu]` and gets the warning for an unknown key.
- The name is the name of the variable in the FMU, in the same case, so `Q_HumApp.k` and `q_HumApp.k` are
  two start values. The value is in the unit of the FMU. A comment goes on its own line.
- A variable can be set if it is a parameter, an input that is not in the `.fmc` file, or has
  `initial="exact"` or `"approx"` in `modelDescription.xml`.
- `ecosim-client-fmu-v2` takes Real, Integer and Boolean variables. `ecosim-client-fmu-v3` takes Float32,
  Float64, the Int and UInt types and Boolean, but no arrays. A Boolean is `true`, `false`, `yes` or `no`.
- The client stops at start-up for a name the FMU does not have, a variable that cannot be set, a value
  of the wrong type, a name that is there twice and a line without `=`. `--validate-fmu-file-only` reports
  the same.
- Start values used to be written in a `[start_values]` section. The client stops for an ini file that
  still has this section and says how to write it now.
- A value outside `min` and `max` of the FMU gets a warning at start-up and is set anyway. If the FMU does
  not accept it, the run fails at the start.
- The values the FMU gets are listed under `Start values` in the `CLIENT CONFIG` block at start-up.
- A restore with `--restore-simulation-run` needs the start values of the aborted run.
- The MATLAB, Pyro5 and Python clients do not read start values.
"""
