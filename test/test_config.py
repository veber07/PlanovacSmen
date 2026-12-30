import os
import sys
import unittest

FOLDER = os.path.dirname(__file__)
sys.path.append(os.path.join(FOLDER, "..", "src"))

from config import ConfigError, create_rule, create_staffing, load_problem
from rules import QualificationRule
from search import find_schedules
from shift import Shift

SHIFTS = [Shift(0, "denní", 1)]


class TestConfig(unittest.TestCase):

    def test_vo1_from_file(self):
        problem = load_problem(os.path.join(FOLDER, "..", "config", "vo1.json"))
        schedules = list(find_schedules(problem, []))
        self.assertEqual(4, len(schedules))

    def test_later_staffing_wins(self):
        staffing = create_staffing([{"kind": "denní", "size": 3},
                                    {"kind": "denní", "size": 2, "weekdays": ["So", "Ne"]},
                                    {"kind": "noční", "size": 2}])
        self.assertEqual(3, staffing["denní"]["Pá"])
        self.assertEqual(2, staffing["denní"]["So"])

    def test_missing_night_is_error(self):
        with self.assertRaises(ConfigError):
            create_staffing([{"kind": "denní", "size": 1}])

    def test_misspelled_doctor_is_error(self):
        with self.assertRaises(ConfigError):
            create_rule({"rule": "forbidden", "doctor": "Adma"}, {"Adam": []}, SHIFTS)

    def test_week_outside_plan_is_error(self):
        with self.assertRaises(ConfigError):
            create_rule({"rule": "forbidden", "doctor": "Adam", "weeks": [2]}, {"Adam": []}, SHIFTS)

    def test_qualified_doctors_are_found(self):
        doctors = {"Adam": ["chirurgie"], "Eva": []}
        rule = create_rule({"rule": "qualification", "qualification": "chirurgie"}, doctors, SHIFTS)
        self.assertIsInstance(rule, QualificationRule)
        self.assertEqual(["Adam"], rule.qualified_doctors)

    def test_missing_file_is_error(self):
        with self.assertRaises(ConfigError):
            load_problem("neexistuje.json")


if __name__ == "__main__":
    unittest.main()
