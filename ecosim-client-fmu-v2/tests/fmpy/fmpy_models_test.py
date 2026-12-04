from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import List
from uuid import uuid4

import fmpy

from ecosim_test_common.resources.simulations.house_simulation_data import HouseSimulationData


@dataclass
class FMUInput:
    value_name: str
    init_value: float
    increase_by_step: float


@HouseSimulationData.skip_unless_fmpy_loads_the_fmus()
def test_fmpy_houses_weather() -> None:
    _execute_fmu(
        fmu_file=HouseSimulationData.fmu_file("weather"),
        steps=12,
        step_size=60000,
        inputs=[],
        outputs=["dir_sol_irradiance", "T_out"],
    )


@HouseSimulationData.skip_unless_fmpy_loads_the_fmus()
def test_fmpy_houses_house() -> None:
    _execute_fmu(
        fmu_file=HouseSimulationData.fmu_file("house"),
        steps=10,
        step_size=100,
        inputs=[
            FMUInput(
                value_name="T_out",
                init_value=220.0,
                increase_by_step=0.5,
            ),
            FMUInput(
                value_name="ventilation_pressure_control_signal",
                init_value=1.0,
                increase_by_step=1.5,
            ),
            FMUInput(
                value_name="heating_heatExchanger_control_signal",
                init_value=1.2,
                increase_by_step=1.7,
            ),
            FMUInput(
                value_name="vetnilation_valve_control_signal",
                init_value=1.5,
                increase_by_step=1.9,
            ),
            FMUInput(
                value_name="dir_sol_iradiance",
                init_value=1.7,
                increase_by_step=0.8,
            ),
        ],
        outputs=["room_temperature"],
    )


@HouseSimulationData.skip_unless_fmpy_loads_the_fmus()
def test_fmpy_houses_heating() -> None:
    _execute_fmu(
        fmu_file=HouseSimulationData.fmu_file("heating"),
        steps=10,
        step_size=60,
        inputs=[
            FMUInput(
                value_name="T_room",
                init_value=220.0,
                increase_by_step=20.0,
            ),
        ],
        outputs=["heating_control_signal"],
    )


@HouseSimulationData.skip_unless_fmpy_loads_the_fmus()
def test_fmpy_houses_ventilation() -> None:
    _execute_fmu(
        fmu_file=HouseSimulationData.fmu_file("ventilation"),
        steps=10,
        step_size=60,
        inputs=[
            FMUInput(
                value_name="T_room",
                init_value=220.0,
                increase_by_step=10.0,
            ),
        ],
        outputs=["ventilation_pressure_control_signal", "ventilation_valve_control_signal"],
    )


def _execute_fmu(
    fmu_file: Path,
    steps: int,
    step_size: float,
    inputs: List[FMUInput],
    outputs: List[str],
) -> None:
    print("")
    print("")
    unzip_dir = fmpy.extract(fmu_file)
    model_description = fmpy.read_model_description(fmu_file)

    fmu_instance = fmpy.fmi2.FMU2Slave(
        guid=model_description.guid,
        unzipDirectory=unzip_dir,
        modelIdentifier=model_description.coSimulation.modelIdentifier,
        instanceName=str(uuid4()),
    )

    fmu_instance.instantiate()
    fmu_instance.setupExperiment(startTime=0.0)
    fmu_instance.enterInitializationMode()
    fmu_instance.exitInitializationMode()

    value_references = {var.name: var.valueReference for var in model_description.modelVariables}

    print("=== INPUT")
    print(f"Steps: {steps}")
    print(f"Step size: {step_size}")
    for fmu_input in inputs:
        fmu_instance.setReal([value_references[fmu_input.value_name]], [fmu_input.init_value])
        print(
            f"Inputs: {fmu_instance.getReal([value_references[fmu_input.value_name]])} | Increase by: {fmu_input.increase_by_step}",
        )
    print("")
    print("")

    for current_step in range(steps):
        for fmu_input in inputs:
            fmu_instance.setReal(
                [value_references[fmu_input.value_name]],
                [fmu_input.init_value + (current_step * fmu_input.increase_by_step)],
            )
        fmu_instance.doStep(
            currentCommunicationPoint=current_step * step_size,
            communicationStepSize=step_size,
        )
        print(f"=== RESULT: Step {current_step}")
        for output in outputs:
            print(f"{output}: {fmu_instance.getReal([value_references[output]])}")
        print("")
        print("")

    fmu_instance.freeInstance()
    shutil.rmtree(unzip_dir)
