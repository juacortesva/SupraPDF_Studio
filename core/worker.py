"""
Worker genérico para ejecutar operaciones PDF en segundo plano.
Previene que la UI se congele durante operaciones largas y unifica las señales
(.progress, .status, .status_message, .finished, .error) en todos los paneles.
"""
from __future__ import annotations

import inspect
from PySide6.QtCore import QThread, Signal


class _ProgressSignalProxy:
    """Proxy sobre Signal(int, str) que admite emit(pct) y emit(pct, msg) indistintamente."""

    def __init__(self, qt_signal, worker: "PDFWorker"):
        self._sig = qt_signal
        self._worker = worker

    def connect(self, slot, *args, **kwargs):
        return self._sig.connect(slot, *args, **kwargs)

    def disconnect(self, *args, **kwargs):
        return self._sig.disconnect(*args, **kwargs)

    def emit(self, pct: int, msg: str = None):
        self._worker._last_pct = int(pct)
        if msg is not None:
            self._worker._last_msg = str(msg)
        self._sig.emit(self._worker._last_pct, self._worker._last_msg)


class _StatusSignalProxy:
    """Proxy para .status que sincroniza .status, .status_message y .progress."""

    def __init__(self, status_sig, status_msg_sig, progress_sig, worker: "PDFWorker"):
        self._status_sig = status_sig
        self._status_msg_sig = status_msg_sig
        self._progress_sig = progress_sig
        self._worker = worker

    def connect(self, slot, *args, **kwargs):
        return self._status_sig.connect(slot, *args, **kwargs)

    def disconnect(self, *args, **kwargs):
        return self._status_sig.disconnect(*args, **kwargs)

    def emit(self, msg: str):
        text = str(msg)
        self._worker._last_msg = text
        self._status_sig.emit(text)
        self._status_msg_sig.emit(text)
        self._progress_sig.emit(self._worker._last_pct, text)


class _FinishedSignalProxy:
    """
    Proxy para .finished que soporta tanto slots de 1 argumento `(result,)`
    como slots de 2 argumentos `(success: bool, result: object)`, así como
    llamadas a `.emit(result)` o `.emit(success, result)`.
    """

    def __init__(self, sig_two_args, sig_one_arg):
        self._sig2 = sig_two_args
        self._sig1 = sig_one_arg

    def connect(self, slot, *args, **kwargs):
        try:
            sig = inspect.signature(slot)
            params = [
                p for p in sig.parameters.values()
                if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
            ]
            has_varargs = any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in sig.parameters.values())
            if not has_varargs and len(params) == 1:
                return self._sig1.connect(slot, *args, **kwargs)
        except Exception:
            pass
        return self._sig2.connect(slot, *args, **kwargs)

    def disconnect(self, *args, **kwargs):
        for s in (self._sig2, self._sig1):
            try:
                s.disconnect(*args, **kwargs)
            except Exception:
                pass

    def emit(self, *args):
        if len(args) == 1:
            self._sig1.emit(args[0])
            self._sig2.emit(True, args[0])
        elif len(args) >= 2:
            ok = bool(args[0])
            val = args[1]
            self._sig2.emit(ok, val)
            if ok:
                self._sig1.emit(val)


class PDFWorker(QThread):
    """Worker thread para operaciones PDF asíncronas con señales unificadas."""

    # Señales nativas Qt subyacentes
    progress = Signal(int, str)          # (porcentaje 0-100, mensaje descriptivo)
    status = Signal(str)                 # Actualización de estado
    status_message = Signal(str)         # Alias retrocompatible de status
    finished = Signal(bool, object)      # (éxito, resultado_u_objeto)
    _finished_single = Signal(object)    # Canal para slots de 1 parámetro (resultado)
    error = Signal(str)                  # Mensaje de error en caso de excepción

    def __init__(self, operation_fn=None, *args, **kwargs):
        super().__init__()
        self._operation_fn = operation_fn
        self._args = args
        self._kwargs = kwargs
        self._cancelled = False
        self._last_pct: int = 0
        self._last_msg: str = ""

        # Envolver señales de instancia para admitir múltiples firmas de emisión y conexión
        self._raw_progress = self.progress
        self._raw_status = self.status
        self._raw_status_message = self.status_message
        self._raw_finished = self.finished

        self.progress = _ProgressSignalProxy(self._raw_progress, self)
        self.status = _StatusSignalProxy(
            self._raw_status, self._raw_status_message, self._raw_progress, self
        )
        self.status_message = self.status
        self.finished = _FinishedSignalProxy(self._raw_finished, self._finished_single)

    def run(self):
        if self._operation_fn is None:
            return
        try:
            result = self._operation_fn(
                *self._args,
                progress_callback=self.progress.emit,
                status_callback=self.status.emit,
                **self._kwargs
            )
            if result is not None and result is not False:
                self.finished.emit(True, result)
            else:
                err_msg = "Operación fallida."
                self.error.emit(err_msg)
                self._raw_finished.emit(False, err_msg)
        except Exception as e:
            err_msg = str(e)
            self.error.emit(err_msg)
            self._raw_finished.emit(False, err_msg)

    def cancel(self):
        self._cancelled = True
        self.requestInterruption()
