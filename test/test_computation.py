"""Autor: Martin Veber, C4a, SPŠE Ječná. Použití AI je popsané v doc/dokumentace.md."""
import os
import sys
import tempfile
import time
import unittest

FOLDER = os.path.dirname(__file__)
sys.path.append(os.path.join(FOLDER, "..", "src"))

from computation import Computation
from config import load_problem


def start_computation(name, timeout=None, processes=4):
    """
    Spustí výpočet zadání ze složky config.
    :return: spuštěný výpočet
    """
    problem = load_problem(os.path.join(FOLDER, "..", "config", name + ".json"))
    problem.timeout = timeout
    problem.processes = processes
    computation = Computation(problem, tempfile.mkdtemp(), lambda finished: None)
    computation.start()
    return computation


class TestComputation(unittest.TestCase):

    def test_vo1_finds_all_and_writes_logs(self):
        computation = start_computation("vo1")
        computation.listener.join()
        self.assertEqual(4, computation.found.value)
        self.assertEqual(4, len(computation.schedules))
        self.assertEqual(4 + 2, len(os.listdir(computation.log_folder)))

    def test_vu3_finds_exactly_ten_different(self):
        computation = start_computation("vu3")
        computation.listener.join()
        self.assertEqual(10, computation.found.value)
        self.assertEqual(10, len({str(schedule) for schedule in computation.schedules}))

    def test_pause_resume_and_stop(self):
        computation = start_computation("vt2")
        time.sleep(0.5)
        computation.pause()
        time.sleep(0.5)
        found = computation.found.value
        time.sleep(0.5)
        self.assertEqual(found, computation.found.value)
        computation.resume()
        time.sleep(0.5)
        self.assertGreater(computation.found.value, found)
        computation.pause()
        computation.stop("test")
        computation.listener.join(5)
        self.assertFalse(computation.is_active())
        self.assertFalse([worker for worker in computation.workers if worker.is_alive()])

    def test_timeout_ignores_pause(self):
        computation = start_computation("vt2", timeout=1)
        computation.pause()
        time.sleep(1.5)
        self.assertEqual("pozastaveno", computation.state)
        computation.resume()
        computation.listener.join(5)
        self.assertIn("vypršel časový limit", computation.state)

    def test_killed_worker_does_not_block_the_rest(self):
        for processes in (4, 1):
            computation = start_computation("vt2", processes=processes)
            time.sleep(0.5)
            computation.pause()
            time.sleep(0.3)
            computation.workers[0].kill()
            computation.listener.join(10)
            self.assertIn("CHYBA", computation.state)

    def test_killed_worker_is_noticed_while_others_compute(self):
        computation = start_computation("vt2")
        time.sleep(0.5)
        computation.workers[0].kill()
        computation.listener.join(3)
        self.assertIn("CHYBA", computation.state)


if __name__ == "__main__":
    unittest.main()
