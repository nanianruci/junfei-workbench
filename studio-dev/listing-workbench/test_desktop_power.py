import unittest
from unittest.mock import Mock, patch

import desktop_power


class DesktopPowerTests(unittest.TestCase):
    def test_windows_request_is_released_even_if_server_exits_with_an_error(self):
        kernel = Mock()
        kernel.SetThreadExecutionState.return_value = 1
        with patch.object(desktop_power.sys, 'platform', 'win32'), patch.object(
                desktop_power.ctypes, 'WinDLL', return_value=kernel, create=True):
            with self.assertRaisesRegex(RuntimeError, 'server exit'):
                with desktop_power.prevent_idle_sleep():
                    raise RuntimeError('server exit')
        self.assertEqual([call.args for call in kernel.SetThreadExecutionState.call_args_list],
                         [(0x80000001,), (0x80000000,)])

    def test_failed_windows_request_keeps_the_server_available(self):
        kernel = Mock()
        kernel.SetThreadExecutionState.return_value = 0
        with patch.object(desktop_power.sys, 'platform', 'win32'), patch.object(
                desktop_power.ctypes, 'WinDLL', return_value=kernel, create=True):
            with self.assertLogs(level='WARNING'):
                with desktop_power.prevent_idle_sleep():
                    pass
        kernel.SetThreadExecutionState.assert_called_once_with(0x80000001)

    def test_other_platforms_leave_power_management_to_the_host(self):
        with patch.object(desktop_power.sys, 'platform', 'linux'), patch.object(
                desktop_power.ctypes, 'WinDLL', create=True) as load:
            with desktop_power.prevent_idle_sleep():
                pass
        load.assert_not_called()
