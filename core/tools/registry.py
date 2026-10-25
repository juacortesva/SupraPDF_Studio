"""
Catálogo Unificado de Herramientas y Orquestador Multitarea para SupraPDF Studio (v1.1.0).
Proporciona ToolRegistry fuertemente tipado, decorador @register_tool y orquestador ExecutionPlan
con gestión automática de temporales y rollback en caso de fallo parcial.
"""

from __future__ import annotations

import os
import time
import inspect
import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Type, Union


@dataclass
class ToolResult:
    """
    Resultado estructurado de la ejecución de una herramienta en el sistema.
    """
    success: bool
    data: Any = None
    output_files: List[str] = field(default_factory=list)
    error_message: Optional[str] = None
    execution_time_seconds: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, Any]:
        """Serializa el resultado a un diccionario estándar."""
        return {
            "success": self.success,
            "data": self.data,
            "output_files": self.output_files,
            "error_message": self.error_message,
            "execution_time_seconds": round(self.execution_time_seconds, 4),
            "metadata": self.metadata
        }

    def raise_on_error(self) -> None:
        """Lanza una excepción si la ejecución de la herramienta fracasó."""
        if not self.success:
            raise RuntimeError(self.error_message or "Error desconocido durante la ejecución de la herramienta.")


@dataclass
class ToolParameter:
    """
    Especificación de parámetro tipado para una herramienta del catálogo.
    """
    name: str
    type: Union[Type, Tuple[Type, ...]]
    required: bool = True
    default: Any = None
    description: str = ""
    validator: Optional[Callable[[Any], bool]] = None

    def validate(self, value: Any) -> Any:
        """
        Valida que el valor coincida con el tipo y pase la función validadora.
        Lanza TypeError o ValueError si la validación falla.
        """
        if value is None:
            if self.required:
                raise ValueError(f"El parámetro obligatorio '{self.name}' no puede ser None.")
            return self.default

        # Validación de tipo (permitiendo compatibilidad int -> float si type es float)
        expected_type = self.type
        if expected_type is float and isinstance(value, (int, float)):
            valid_type = True
        elif isinstance(expected_type, (tuple, list)):
            valid_type = any(isinstance(value, t) for t in expected_type)
        else:
            valid_type = isinstance(value, expected_type)

        if not valid_type:
            raise TypeError(
                f"Parámetro '{self.name}' esperaba tipo {getattr(expected_type, '__name__', str(expected_type))}, "
                f"pero recibió {type(value).__name__}."
            )

        # Validación lógica adicional si se especificó validador
        if self.validator is not None:
            try:
                is_valid = self.validator(value)
            except Exception as e:
                raise ValueError(f"Error en validador de parámetro '{self.name}': {e}") from e

            if not is_valid:
                raise ValueError(f"El valor '{value}' no satisface el validador del parámetro '{self.name}'.")

        return value


@dataclass
class ToolMetadata:
    """
    Metadatos descriptivos, contractuales y operativos de una herramienta.
    """
    name: str
    description: str
    category: str
    parameters: Dict[str, ToolParameter] = field(default_factory=dict)
    is_destructive: bool = False
    supports_batch: bool = False
    handler: Optional[Callable[..., ToolResult]] = None


class ToolRegistry:
    """
    Singleton thread-safe que gestiona el catálogo unificado de herramientas de SupraPDF Studio.
    Permite introspección, validación de parámetros previa a la ejecución y ejecución tipada.
    """
    _instance: Optional[ToolRegistry] = None
    _lock = threading.RLock()

    def __new__(cls, *args, **kwargs) -> ToolRegistry:
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super().__new__(cls)
                    cls._instance._tools = {}
                    cls._instance._registry_lock = threading.RLock()
        return cls._instance

    @classmethod
    def get_instance(cls) -> ToolRegistry:
        """Retorna la instancia global única del registro."""
        return cls()

    def register(
        self,
        metadata: ToolMetadata,
        handler: Optional[Callable[..., ToolResult]] = None
    ) -> None:
        """
        Registra una herramienta en el catálogo.
        Si se suministra handler, se asocia a la metadata.
        """
        with self._registry_lock:
            if handler:
                metadata.handler = handler
            if not metadata.handler:
                raise ValueError(f"La herramienta '{metadata.name}' no tiene un handler ejecutable asociado.")
            self._tools[metadata.name] = metadata

    def unregister(self, name: str) -> bool:
        """Elimina una herramienta del catálogo por su nombre."""
        with self._registry_lock:
            if name in self._tools:
                del self._tools[name]
                return True
            return False

    def get_tool(self, name: str) -> Optional[ToolMetadata]:
        """Obtiene la metadata de una herramienta si existe."""
        with self._registry_lock:
            return self._tools.get(name)

    def has_tool(self, name: str) -> bool:
        """Verifica si una herramienta está registrada."""
        with self._registry_lock:
            return name in self._tools

    def list_tools(self, category: Optional[str] = None) -> List[ToolMetadata]:
        """Retorna una lista de todas las herramientas registradas, opcionalmente filtradas por categoría."""
        with self._registry_lock:
            tools = list(self._tools.values())
            if category:
                tools = [t for t in tools if t.category.lower() == category.lower()]
            return sorted(tools, key=lambda x: x.name)

    def validate_parameters(self, name: str, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Valida rigurosamente los parámetros pasados a una herramienta frente a su especificación.
        Retorna el diccionario de parámetros normalizado con valores predeterminados aplicados.
        """
        with self._registry_lock:
            tool = self._tools.get(name)
            if not tool:
                raise KeyError(f"Herramienta '{name}' no encontrada en el ToolRegistry.")

            validated_kwargs: Dict[str, Any] = {}
            provided_keys = set(kwargs.keys())
            expected_keys = set(tool.parameters.keys())

            # Detectar argumentos inesperados desconocidos
            unknown_keys = provided_keys - expected_keys
            if unknown_keys:
                raise ValueError(
                    f"Parámetros desconocidos proporcionados a '{name}': {', '.join(sorted(unknown_keys))}."
                )

            # Validar cada parámetro esperado
            for param_name, param_spec in tool.parameters.items():
                if param_name in kwargs:
                    raw_val = kwargs[param_name]
                    validated_kwargs[param_name] = param_spec.validate(raw_val)
                elif param_spec.required:
                    raise ValueError(f"Falta el parámetro obligatorio '{param_name}' para la herramienta '{name}'.")
                else:
                    validated_kwargs[param_name] = param_spec.default

            return validated_kwargs

    def execute(self, name: str, **kwargs: Any) -> ToolResult:
        """
        Ejecuta de manera segura y desacoplada una herramienta por su nombre,
        validando argumentos, midiendo tiempo de ejecución y capturando excepciones.
        """
        start_time = time.perf_counter()
        try:
            with self._registry_lock:
                tool = self._tools.get(name)
                if not tool:
                    return ToolResult(
                        success=False,
                        error_message=f"Herramienta '{name}' no registrada en ToolRegistry.",
                        execution_time_seconds=time.perf_counter() - start_time
                    )
                handler = tool.handler

            # Validación de contrato de parámetros
            validated_params = self.validate_parameters(name, kwargs)

            # Invocación del handler
            result = handler(**validated_params)

            elapsed = time.perf_counter() - start_time
            if isinstance(result, ToolResult):
                result.execution_time_seconds = elapsed
                return result
            else:
                # Si el handler retornó un valor plano, lo encapsula
                return ToolResult(
                    success=True,
                    data=result,
                    execution_time_seconds=elapsed
                )

        except Exception as e:
            elapsed = time.perf_counter() - start_time
            return ToolResult(
                success=False,
                error_message=f"Fallo en la ejecución de '{name}': {str(e)}",
                execution_time_seconds=elapsed
            )

    def clear(self) -> None:
        """Limpia todas las herramientas registradas (útil para pruebas unitarias)."""
        with self._registry_lock:
            self._tools.clear()


def register_tool(
    name: str,
    description: str,
    category: str,
    parameters: Optional[Dict[str, ToolParameter]] = None,
    is_destructive: bool = False,
    supports_batch: bool = False,
    registry: Optional[ToolRegistry] = None
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """
    Decorador para registrar funciones como herramientas fuertemente tipadas en ToolRegistry.
    """
    target_registry = registry or ToolRegistry.get_instance()

    def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
        params = parameters or {}
        metadata = ToolMetadata(
            name=name,
            description=description,
            category=category,
            parameters=params,
            is_destructive=is_destructive,
            supports_batch=supports_batch,
            handler=fn
        )
        target_registry.register(metadata, handler=fn)
        return fn

    return decorator


@dataclass
class ExecutionStep:
    """
    Representa un paso atómico dentro de un ExecutionPlan.
    """
    step_id: str
    tool_name: str
    params: Dict[str, Any]
    is_temporary_output: bool = False
    result: Optional[ToolResult] = None


@dataclass
class PlanExecutionResult:
    """
    Resultado global de la ejecución de un ExecutionPlan.
    """
    success: bool
    step_results: Dict[str, ToolResult] = field(default_factory=dict)
    final_output_files: List[str] = field(default_factory=list)
    failed_step_id: Optional[str] = None
    error_message: Optional[str] = None
    total_execution_time: float = 0.0


class ExecutionPlan:
    """
    Orquestador de pipelines multitarea y flujos encadenados.
    Permite:
    1. Encadenar pasos con resolución de dependencias ('$step_id.output_path').
    2. Seguimiento de archivos temporales intermedios con limpieza automática.
    3. Rollback inmediato de archivos creados si ocurre un fallo en cualquier paso intermedio.
    """

    def __init__(self, plan_id: Optional[str] = None):
        self.plan_id = plan_id or f"plan_{int(time.time()*1000)}"
        self.steps: List[ExecutionStep] = []
        self._created_files: List[str] = []
        self._temporary_files: List[str] = []

    def add_step(
        self,
        step_id: str,
        tool_name: str,
        params: Dict[str, Any],
        is_temporary_output: bool = False
    ) -> ExecutionPlan:
        """Agrega un paso al pipeline de ejecución."""
        if any(s.step_id == step_id for s in self.steps):
            raise ValueError(f"Ya existe un paso con step_id='{step_id}' en este plan.")
        self.steps.append(ExecutionStep(
            step_id=step_id,
            tool_name=tool_name,
            params=params,
            is_temporary_output=is_temporary_output
        ))
        return self

    def _resolve_params(
        self,
        raw_params: Dict[str, Any],
        completed_results: Dict[str, ToolResult]
    ) -> Dict[str, Any]:
        """
        Resuelve referencias dinámicas en los parámetros, como:
        '$step1.output_files[0]' o '$step1.output_path' o '$step1.data.prop'
        """
        resolved: Dict[str, Any] = {}
        for k, v in raw_params.items():
            if isinstance(v, str) and v.startswith("$"):
                # Formato: $step_id.field o $step_id
                expr = v[1:]
                parts = expr.split(".", 1)
                ref_step_id = parts[0]
                if ref_step_id not in completed_results:
                    raise KeyError(f"Paso de referencia '{ref_step_id}' no encontrado en resultados previos.")

                prev_result = completed_results[ref_step_id]

                if len(parts) == 1:
                    resolved[k] = prev_result.data
                else:
                    prop = parts[1]
                    if prop in ("output_path", "output_file"):
                        if prev_result.output_files:
                            resolved[k] = prev_result.output_files[0]
                        else:
                            raise ValueError(f"El paso '{ref_step_id}' no generó archivos de salida para '{v}'.")
                    elif prop == "output_files":
                        resolved[k] = prev_result.output_files
                    elif prop == "data":
                        resolved[k] = prev_result.data
                    elif isinstance(prev_result.data, dict) and prop in prev_result.data:
                        resolved[k] = prev_result.data[prop]
                    elif hasattr(prev_result, prop):
                        resolved[k] = getattr(prev_result, prop)
                    else:
                        raise KeyError(f"No se pudo resolver propiedad '{prop}' en el resultado de '{ref_step_id}'.")
            elif isinstance(v, list):
                # Soporte para listas con referencias (ej. lista de archivos)
                resolved_list = []
                for item in v:
                    if isinstance(item, str) and item.startswith("$"):
                        expr = item[1:]
                        parts = expr.split(".", 1)
                        ref_step_id = parts[0]
                        prev_res = completed_results.get(ref_step_id)
                        if prev_res and prev_res.output_files:
                            resolved_list.append(prev_res.output_files[0])
                        else:
                            resolved_list.append(item)
                    else:
                        resolved_list.append(item)
                resolved[k] = resolved_list
            else:
                resolved[k] = v

        return resolved

    def rollback(self) -> None:
        """
        Elimina de disco todos los archivos creados durante la ejecución
        del plan si ocurrió un error en un paso posterior.
        """
        all_to_remove = set(self._created_files + self._temporary_files)
        for filepath in all_to_remove:
            if filepath and os.path.exists(filepath):
                try:
                    os.remove(filepath)
                except OSError:
                    pass
        self._created_files.clear()
        self._temporary_files.clear()

    def cleanup_temporaries(self) -> None:
        """Elimina de disco únicamente los archivos marcados como temporales intermedios."""
        for filepath in self._temporary_files:
            if filepath and os.path.exists(filepath):
                try:
                    os.remove(filepath)
                except OSError:
                    pass
        self._temporary_files.clear()

    def execute(self, registry: Optional[ToolRegistry] = None) -> PlanExecutionResult:
        """
        Ejecuta secuencialmente todos los pasos del plan.
        Si un paso falla, se interrumpe el flujo, se invoca rollback() y se retorna resultado de fallo.
        Al finalizar con éxito, se purgan automáticamente los archivos temporales intermedios.
        """
        target_registry = registry or ToolRegistry.get_instance()
        start_time = time.perf_counter()
        completed_results: Dict[str, ToolResult] = {}
        final_files: List[str] = []

        for step in self.steps:
            # 1. Resolver parámetros con salidas de pasos previos
            try:
                resolved_params = self._resolve_params(step.params, completed_results)
            except Exception as e:
                self.rollback()
                return PlanExecutionResult(
                    success=False,
                    step_results=completed_results,
                    failed_step_id=step.step_id,
                    error_message=f"Error resolviendo dependencias de paso '{step.step_id}': {e}",
                    total_execution_time=time.perf_counter() - start_time
                )

            # 2. Ejecutar herramienta
            result = target_registry.execute(step.tool_name, **resolved_params)
            step.result = result
            completed_results[step.step_id] = result

            if not result.success:
                # Fallo detectado: abortar y ejecutar rollback
                self.rollback()
                return PlanExecutionResult(
                    success=False,
                    step_results=completed_results,
                    failed_step_id=step.step_id,
                    error_message=f"Fallo en paso '{step.step_id}' ({step.tool_name}): {result.error_message}",
                    total_execution_time=time.perf_counter() - start_time
                )

            # Rastrear archivos producidos
            for f in result.output_files:
                if step.is_temporary_output:
                    self._temporary_files.append(f)
                else:
                    self._created_files.append(f)
                    final_files.append(f)

        # 3. Limpieza de temporales al completar con éxito
        self.cleanup_temporaries()

        return PlanExecutionResult(
            success=True,
            step_results=completed_results,
            final_output_files=final_files,
            total_execution_time=time.perf_counter() - start_time
        )
