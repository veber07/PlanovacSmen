import os
import sys
import tempfile
import time
import unittest

FOLDER = os.path.dirname(__file__)
sys.path.append(os.path.join(FOLDER, "..", "src"))

from computation import Computation
from config import load_problem


def start_computation(name, timeout=None):
    """
    Spustí výpočet zadání ze složky config.
    :param name: název souboru
    :param timeout: časový limit v sekundách
    :return: spuštěný výpočet
    """
    problem = load_problem(os.path.join(FOLDER, "..", "config", name))
    problem.timeout = timeout
    computation = Computation(problem, tempfile.mkdtemp(), lambda: None)
    computation.start()
    return computation


class TestComputation(unittest.TestCase):

    def test_vo1_finds_all(self):
        computation = start_computation("vo1.json")
        computation.listener.join()
        self.assertEqual(4, computation.found.value)
        self.assertEqual(4, len(computation.schedules))

    def test_vu3_finds_exactly_ten_different(self):
        computation = start_computation("vu3.json")
        computation.listener.join()
        different = {str(schedule) for schedule in computation.schedules}
        self.assertEqual(10, computation.found.value)
        self.assertEqual(10, len(different))

    def test_pause_resume_and_stop(self):
        computation = start_computation("vt2.json")
        time.sleep(1)
        self.assertTrue(computation.pause())
        self.assertFalse(computation.pause())
        time.sleep(1)
        found = computation.found.value
        time.sleep(1)
        self.assertEqual(found, computation.found.value)
        self.assertTrue(computation.resume())
        time.sleep(1)
        self.assertGreater(computation.found.value, found)
        computation.stop()
        for worker in computation.workers:
            self.assertFalse(worker.is_alive())

    def test_stop_during_pause_does_not_hang(self):
        computation = start_computation("vt2.json")
        computation.pause()
        computation.stop()
        self.assertFalse(computation.is_active())

    def test_timeout_stops_and_ignores_pause(self):
        computation = start_computation("vt2.json", 2)
        time.sleep(1)
        computation.pause()
        time.sleep(2)
        self.assertEqual("pozastaveno", computation.state)
        computation.resume()
        computation.listener.join(5)
        self.assertIn("vypršel časový limit", computation.state)
        self.assertLess(computation.elapsed(), 3)

    def test_each_process_and_thread_has_log(self):
        computation = start_computation("vo1.json")
        computation.listener.join()
        self.assertEqual(4 + 2, len(os.listdir(computation.log_folder)))

    def test_killed_worker_is_reported(self):
        computation = start_computation("vt2.json")
        time.sleep(0.5)
        computation.workers[0].kill()
        computation.pause()
        computation.listener.join(10)
        self.assertIn("CHYBA", computation.state)


if __name__ == "__main__":
    unittest.main()
