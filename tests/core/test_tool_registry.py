"""
Pruebas unitarias para el catálogo desacoplado de herramientas y el orquestador multitarea
(core/tools/registry.py). Certifica el registro tipado, la validación de schemas y el rollback.
"""

import os
import tempfile
import pytest
from typing import List, Dict, Any

from core.tools.registry import (
    ToolResult,
    ToolParameter,
    ToolMetadata,
    ToolRegistry,
    register_tool,
    ExecutionStep,
    ExecutionPlan,
    PlanExecutionResult
)


@pytest.fixture(autouse=True)
def clean_registry():
    """Limpia el singleton ToolRegistry antes de cada prueba para aislar el entorno."""
    registry = ToolRegistry.get_instance()
    registry.clear()
    yield registry
    registry.clear()


class TestToolRegistryContract:
    """Pruebas de registro, introspección y validación de parámetros."""

    def test_register_and_list_tools(self, clean_registry):
        @register_tool(
            name="test_echo",
            description="Herramienta de prueba que repite el mensaje",
            category="testing",
            parameters={
                "message": ToolParameter(name="message", type=str, required=True, description="Mensaje a repetir"),
                "repeat_count": ToolParameter(name="repeat_count", type=int, required=False, default=1)
            }
        )
        def echo_handler(message: str, repeat_count: int = 1) -> ToolResult:
            return ToolResult(success=True, data=message * repeat_count)

        assert clean_registry.has_tool("test_echo")
        tool = clean_registry.get_tool("test_echo")
        assert tool is not None
        assert tool.name == "test_echo"
        assert tool.category == "testing"
        assert len(tool.parameters) == 2

        # Filtrado por categoría
        tools = clean_registry.list_tools(category="testing")
        assert len(tools) == 1
        assert tools[0].name == "test_echo"

        tools_empty = clean_registry.list_tools(category="pdf_ocr")
        assert len(tools_empty) == 0

    def test_parameter_validation_success(self, clean_registry):
        @register_tool(
            name="calculate_area",
            description="Calcula área",
            category="math",
            parameters={
                "width": ToolParameter(name="width", type=float, required=True, validator=lambda v: v > 0),
                "height": ToolParameter(name="height", type=float, required=True, validator=lambda v: v > 0),
                "unit": ToolParameter(name="unit", type=str, required=False, default="pt")
            }
        )
        def area_handler(width: float, height: float, unit: str = "pt") -> ToolResult:
            return ToolResult(success=True, data={"area": width * height, "unit": unit})

        # int debe ser aceptado para float
        res = clean_registry.execute("calculate_area", width=10, height=20)
        assert res.success is True
        assert res.data == {"area": 200.0, "unit": "pt"}
        assert res.execution_time_seconds > 0.0

    def test_missing_required_parameter(self, clean_registry):
        @register_tool(
            name="strict_tool",
            description="Herramienta estricta",
            category="testing",
            parameters={
                "required_arg": ToolParameter(name="required_arg", type=str, required=True)
            }
        )
        def strict_handler(required_arg: str) -> ToolResult:
            return ToolResult(success=True)

        res = clean_registry.execute("strict_tool")
        assert res.success is False
        assert "Falta el parámetro obligatorio 'required_arg'" in res.error_message

    def test_parameter_type_mismatch(self, clean_registry):
        @register_tool(
            name="typed_tool",
            description="Herramienta con tipos",
            category="testing",
            parameters={
                "count": ToolParameter(name="count", type=int, required=True)
            }
        )
        def typed_handler(count: int) -> ToolResult:
            return ToolResult(success=True)

        res = clean_registry.execute("typed_tool", count="no_es_un_entero")
        assert res.success is False
        assert "esperaba tipo int" in res.error_message

    def test_parameter_validator_failure(self, clean_registry):
        @register_tool(
            name="validated_tool",
            description="Herramienta validada",
            category="testing",
            parameters={
                "positive_num": ToolParameter(
                    name="positive_num",
                    type=int,
                    required=True,
                    validator=lambda x: x > 0
                )
            }
        )
        def val_handler(positive_num: int) -> ToolResult:
            return ToolResult(success=True)

        res = clean_registry.execute("validated_tool", positive_num=-5)
        assert res.success is False
        assert "no satisface el validador" in res.error_message

    def test_unknown_parameter_rejection(self, clean_registry):
        @register_tool(
            name="known_tool",
            description="Solo parámetros conocidos",
            category="testing",
            parameters={
                "allowed": ToolParameter(name="allowed", type=str, required=True)
            }
        )
        def known_handler(allowed: str) -> ToolResult:
            return ToolResult(success=True)

        res = clean_registry.execute("known_tool", allowed="ok", hacker_param="inyeccion")
        assert res.success is False
        assert "Parámetros desconocidos proporcionados" in res.error_message

    def test_internal_exception_handling(self, clean_registry):
        @register_tool(
            name="crash_tool",
            description="Herramienta que lanza excepción",
            category="testing"
        )
        def crash_handler() -> ToolResult:
            raise ZeroDivisionError("División por cero intencional")

        res = clean_registry.execute("crash_tool")
        assert res.success is False
        assert "División por cero intencional" in res.error_message


class TestExecutionPlan:
    """Pruebas del orquestador multitarea, resolución dinámica de dependencias y rollback."""

    def test_successful_two_step_pipeline(self, clean_registry):
        temp_dir = tempfile.mkdtemp()
        file1 = os.path.join(temp_dir, "step1_output.txt")
        file2 = os.path.join(temp_dir, "final_output.txt")

        @register_tool(
            name="step1_generate",
            description="Paso 1",
            category="pipeline",
            parameters={
                "out_path": ToolParameter(name="out_path", type=str, required=True)
            }
        )
        def step1_fn(out_path: str) -> ToolResult:
            with open(out_path, "w", encoding="utf-8") as f:
                f.write("CONTENIDO_PASO_1")
            return ToolResult(success=True, output_files=[out_path], data={"chars": 16})

        @register_tool(
            name="step2_transform",
            description="Paso 2",
            category="pipeline",
            parameters={
                "in_path": ToolParameter(name="in_path", type=str, required=True),
                "out_path": ToolParameter(name="out_path", type=str, required=True)
            }
        )
        def step2_fn(in_path: str, out_path: str) -> ToolResult:
            with open(in_path, "r", encoding="utf-8") as f:
                c = f.read()
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(c + "_TRANSFORMADO")
            return ToolResult(success=True, output_files=[out_path], data={"done": True})

        # Construir y ejecutar el plan
        plan = ExecutionPlan()
        plan.add_step(
            step_id="gen",
            tool_name="step1_generate",
            params={"out_path": file1},
            is_temporary_output=True
        )
        plan.add_step(
            step_id="trans",
            tool_name="step2_transform",
            params={"in_path": "$gen.output_path", "out_path": file2},
            is_temporary_output=False
        )

        plan_res = plan.execute(registry=clean_registry)

        assert plan_res.success is True
        assert len(plan_res.final_output_files) == 1
        assert plan_res.final_output_files[0] == file2
        assert os.path.exists(file2)

        # El archivo temporal del paso 1 debió ser eliminado automáticamente
        assert not os.path.exists(file1)

        # Limpiar
        if os.path.exists(file2):
            os.remove(file2)
        os.rmdir(temp_dir)

    def test_rollback_on_step_failure(self, clean_registry):
        """
        Certifica que si un paso intermedio falla, todos los archivos creados
        por pasos previos en este plan sean eliminados de disco inmediatamente (Rollback).
        """
        temp_dir = tempfile.mkdtemp()
        file1 = os.path.join(temp_dir, "step1_success.txt")

        @register_tool(
            name="step_ok",
            description="Paso exitoso que crea archivo",
            category="test",
            parameters={
                "path": ToolParameter(name="path", type=str, required=True)
            }
        )
        def step_ok_fn(path: str) -> ToolResult:
            with open(path, "w", encoding="utf-8") as f:
                f.write("ARCHIVO_TEMPORAL_CRITICO")
            return ToolResult(success=True, output_files=[path])

        @register_tool(
            name="step_fail",
            description="Paso que falla forzosamente",
            category="test",
            parameters={
                "trigger_error": ToolParameter(name="trigger_error", type=bool, required=True)
            }
        )
        def step_fail_fn(trigger_error: bool) -> ToolResult:
            return ToolResult(success=False, error_message="Error fatal simulado en paso 2")

        plan = ExecutionPlan()
        plan.add_step("step1", "step_ok", params={"path": file1})
        plan.add_step("step2", "step_fail", params={"trigger_error": True})

        plan_res = plan.execute(registry=clean_registry)

        assert plan_res.success is False
        assert plan_res.failed_step_id == "step2"
        assert "Error fatal simulado en paso 2" in plan_res.error_message

        # Verificación forense del Rollback: file1 NO debe existir en disco
        assert not os.path.exists(file1)

        os.rmdir(temp_dir)
