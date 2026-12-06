"""Keep a running local workbench awake without changing the Windows power plan."""
import ctypes
import logging
import sys
from contextlib import contextmanager


@contextmanager
def prevent_idle_sleep():
    if sys.platform != 'win32':
        yield
        return
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    set_state = kernel.SetThreadExecutionState
    set_state.argtypes = [ctypes.c_uint]
    set_state.restype = ctypes.c_uint
    acquired = bool(set_state(0x80000001))  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
    if not acquired:
        logging.warning('Windows did not accept the workbench idle-sleep request')
    try:
        yield
    finally:
        if acquired:
            set_state(0x80000000)  # Release this thread's request on exit.
