from collections import deque
import io
import os
import unittest
from unittest.mock import patch, Mock

import ac_types
import qte_test
import shm_timing
from roguelike.infrastructure.qte_input import WindowsInput, QTEInputUnavailable, use_input, windows_console_mode


class Keyboard:
    def __init__(self, keys):
        self.keys = deque(keys)

    def kbhit(self):
        return bool(self.keys)

    def getwch(self):
        return self.keys.popleft()


class Clock:
    def __init__(self):
        self.value = 0.0

    def now(self):
        return self.value

    def sleep(self, seconds):
        self.value += seconds


class ScriptInput:
    def __init__(self, clock, times=(), interrupt=False):
        self.clock = clock
        self.times = deque(times)
        self.interrupt = interrupt

    def clear(self):
        pass

    def read_enter(self):
        if self.interrupt:
            raise KeyboardInterrupt
        if self.times and self.clock.now() >= self.times[0]:
            return self.times.popleft()
        return None


class QTEInputTests(unittest.TestCase):
    def test_windows_enter_mash_does_not_drop_queued_presses(self):
        backend = WindowsInput(Keyboard(["\r", "\r", "\r"]), clock=lambda: 0.0)
        self.assertEqual([backend.read_enter() for _ in range(3)], [0, 0, 0])
        self.assertIsNone(backend.read_enter())

    def test_windows_extended_keys_and_crlf(self):
        backend = WindowsInput(Keyboard(["\xe0", "H", "x", "\r", "\n", "\r"]), clock=lambda: 1)
        self.assertEqual(backend.read_enter(), 1)
        self.assertEqual(backend.read_enter(), 1)
        self.assertIsNone(backend.read_enter())

    def test_windows_clear_and_ctrl_c(self):
        keyboard = Keyboard(["a", "\r"])
        backend = WindowsInput(keyboard)
        backend.clear()
        self.assertFalse(keyboard.kbhit())
        keyboard.keys.append("\x03")
        with self.assertRaises(KeyboardInterrupt):
            backend.read_enter()

    def run_qte(self, function, times=(), interrupt=False, **kwargs):
        clock = Clock()
        output = io.StringIO()
        with use_input(ScriptInput(clock, times, interrupt)), patch("sys.stdout", output):
            with patch("time.perf_counter", clock.now), patch("time.sleep", clock.sleep):
                try:
                    result = function(**kwargs)
                except KeyboardInterrupt:
                    self.assertIn("\033[?25h", output.getvalue())
                    raise
        self.assertIn("\033[?25h", output.getvalue())
        return result

    def test_real_timing_algorithm_accepts_zero_timestamp(self):
        result = self.run_qte(shm_timing.timing_bar, times=[0], duration=.2, prompt=None)
        self.assertTrue(result["pressed"])
        self.assertEqual(result["rating"], "perfect")

    def test_timeout_is_miss_even_at_center(self):
        result = self.run_qte(shm_timing.timing_bar, duration=.5, freq_hz=1, fps=100, prompt=None)
        self.assertFalse(result["pressed"])
        self.assertEqual(result["rating"], "miss")

    def test_mash_counts_multiple_real_poll_events(self):
        result = self.run_qte(qte_test.qte_button_mash, times=[0, .01, .02],
                              duration=.1, fps=100, clicks_target=2, decay_per_sec=0, verbose=False)
        self.assertEqual(result["hits"], 3)
        self.assertEqual(result["rating"], "perfect")

    def test_charge_focus_intercept_timeouts_are_misses(self):
        for function, kwargs in (
            (qte_test.qte_charge_bar, {"duration": .01}),
            (qte_test.qte_shrinking_focus, {"duration": .01}),
            (qte_test.qte_rhythm_intercept, {"speed": 10000}),
        ):
            with self.subTest(function=function.__name__):
                result = self.run_qte(function, verbose=False, **kwargs)
                self.assertEqual(result["rating"], "miss")

    def test_ctrl_c_restores_cursor_for_both_qte_families(self):
        for function in (shm_timing.timing_bar, qte_test.qte_button_mash):
            with self.assertRaises(KeyboardInterrupt):
                self.run_qte(function, interrupt=True)

    def test_redirected_stdin_fails_fast_instead_of_hanging(self):
        with patch("sys.stdin", io.StringIO("\n")):
            with self.assertRaises(QTEInputUnavailable):
                shm_timing.timing_bar()

    def test_chain_miss_has_zero_multiplier(self):
        with patch("ac_types.timing_bar", return_value={"rating": "miss", "error_ms": 200}):
            result = ac_types.run_ac("chain", verbose=False)
        self.assertEqual(result["total_mult"], 0)

    def test_remaining_qte_modes_finish_with_shared_input(self):
        for function, kwargs in (
            (qte_test.qte_balance_survive, {"duration": .1}),
            (qte_test.qte_tracking_cover, {"duration": .1}),
            (qte_test.qte_path_nodes, {"length": 20, "speed": 1000}),
        ):
            with self.subTest(function=function.__name__):
                result = self.run_qte(function, times=[0, .01], verbose=False, **kwargs)
                self.assertIn(result["rating"], ("perfect", "great", "good", "miss"))

    @unittest.skipUnless(os.name == "nt", "Windows console mode API")
    def test_windows_restores_exact_input_mode_after_exception(self):
        kernel = Mock()

        def get_mode(handle, pointer):
            pointer._obj.value = 0x207
            return 1

        kernel.GetConsoleMode.side_effect = get_mode
        kernel.SetConsoleMode.return_value = 1
        with patch("ctypes.WinDLL", return_value=kernel), patch("msvcrt.get_osfhandle", return_value=42):
            with self.assertRaises(KeyboardInterrupt):
                with windows_console_mode(Mock()):
                    raise KeyboardInterrupt
        self.assertEqual([call.args[1] for call in kernel.SetConsoleMode.call_args_list], [0x200, 0x207])
