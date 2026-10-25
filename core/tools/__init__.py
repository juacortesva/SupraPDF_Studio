"""
Catálogo Unificado de Herramientas y Orquestación Multitarea para SupraPDF Studio.
"""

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

__all__ = [
    "ToolResult",
    "ToolParameter",
    "ToolMetadata",
    "ToolRegistry",
    "register_tool",
    "ExecutionStep",
    "ExecutionPlan",
    "PlanExecutionResult"
]
