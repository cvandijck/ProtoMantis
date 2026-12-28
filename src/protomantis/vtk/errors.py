"""VTK's errors as Python exceptions: VTK itself only prints them and goes on."""

import re
from collections.abc import Generator
from contextlib import contextmanager

from vtkmodules.vtkCommonCore import VTK_STRING, vtkObject
from vtkmodules.vtkCommonExecutionModel import vtkAlgorithm

# VTK puts "ERROR: In file.cxx, line 1" and "vtkClass (0x55d0): " before what went wrong
_MESSAGE_PREFIX = re.compile(r'^(ERROR|Warning): In .*?\n|^\w+ \((0x)?[0-9a-f]+\): ', re.MULTILINE)


class VTKError(RuntimeError):
    """An error that a VTK object reported."""


@contextmanager
def catch_vtk_errors(algorithm: vtkAlgorithm) -> Generator[None]:
    """Raise the first error that an algorithm or its executive reports in the block.

    Raises:
        VTKError: On leaving the block, if VTK reported an error.
    """
    messages: list[str] = []

    def record_error(_caller: vtkObject, _event: str, message: str) -> None:
        messages.append(_MESSAGE_PREFIX.sub('', message).strip())

    record_error.CallDataType = VTK_STRING  # type: ignore
    sources = (algorithm, algorithm.GetExecutive())
    observers = [
        (source, source.AddObserver('ErrorEvent', record_error))  # type: ignore
        for source in sources
    ]
    try:
        yield
    finally:
        for source, observer in observers:
            source.RemoveObserver(observer)
    if messages:
        raise VTKError(messages[0])
