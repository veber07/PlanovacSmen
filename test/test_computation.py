import os
import sys
import unittest

FOLDER = os.path.dirname(__file__)
sys.path.append(os.path.join(FOLDER, "..", "src"))

from computation import Computation
from config import load_problem


def compute(name):
    """
    Spočítá zadání ze složky config.
    :param name: název souboru
    :return: dokončený výpočet
    """
    computation = Computation(load_problem(os.path.join(FOLDER, "..", "config", name)))
    computation.start()
    computation.wait()
    return computation


class TestComputation(unittest.TestCase):

    def test_vo1_finds_all(self):
        computation = compute("vo1.json")
        self.assertEqual(4, computation.found.value)
        self.assertEqual(4, len(computation.schedules))

    def test_vu3_finds_exactly_ten_different(self):
        computation = compute("vu3.json")
        different = {str(schedule) for schedule in computation.schedules}
        self.assertEqual(10, computation.found.value)
        self.assertEqual(10, len(different))


if __name__ == "__main__":
    unittest.main()
