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
import core.tools.pdf_image_tools  # noqa: F401
import core.tools.document_tools   # noqa: F401
import core.tools.analysis_tools   # noqa: F401
import core.tools.rag_tools        # noqa: F401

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
