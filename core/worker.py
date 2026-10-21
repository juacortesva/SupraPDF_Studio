"""
Worker genérico para ejecutar operaciones PDF en segundo plano.
Previene que la UI se congele durante operaciones largas.
"""
from PySide6.QtCore import QThread, Signal


class PDFWorker(QThread):
    """Worker thread para operaciones PDF asíncronas."""

    # Señales
    progress = Signal(int)          # 0-100
    status_message = Signal(str)    # Mensaje de estado
    finished = Signal(bool, object) # (éxito, resultado_u_objeto)

    def __init__(self, operation_fn, *args, **kwargs):
        super().__init__()
        self._operation_fn = operation_fn
        self._args = args
        self._kwargs = kwargs
        self._cancelled = False

    def run(self):
        try:
            result = self._operation_fn(
                *self._args,
                progress_callback=self.progress.emit,
                status_callback=self.status_message.emit,
                **self._kwargs
            )
            if result:
                self.finished.emit(True, result)
            else:
                self.finished.emit(False, "Operación fallida.")
        except Exception as e:
            self.finished.emit(False, str(e))

    def cancel(self):
        self._cancelled = True
        self.requestInterruption()
