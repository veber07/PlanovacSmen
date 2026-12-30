import os
import sys
import unittest

FOLDER = os.path.dirname(__file__)
sys.path.append(os.path.join(FOLDER, "..", "src"))

from config import load_problem
from diagnosis import find_broken_rules, find_impossible_day, find_obstacles
from rules import CompanionRule, ForbiddenRule
from search import find_schedules


def load(name):
    """
    Načte zadání ze složky config.
    :param name: název souboru
    :return: objekt Problem
    """
    return load_problem(os.path.join(FOLDER, "..", "config", name))


class TestDiagnosis(unittest.TestCase):

    def test_r5x_has_impossible_friday(self):
        self.assertEqual("Pá", find_impossible_day(load("r5x.json")).weekday)

    def test_other_problems_pass(self):
        for name in ("vo1.json", "vt2.json", "vu3.json", "o4v.json"):
            self.assertIsNone(find_impossible_day(load(name)))

    def test_o4v_schedule_meets_assignment(self):
        problem = load("o4v.json")
        schedule = next(find_schedules(problem, []))
        served = {doctor: [] for doctor in problem.doctors}
        for shift, team in zip(problem.shifts, schedule):
            self.assertEqual(3 if shift.kind == "denní" and shift.day % 7 < 5 else 2, len(team))
            if "Eva" in team and "Filip" in team:
                self.assertGreaterEqual(shift.day % 7, 5)
            for doctor in team:
                served[doctor].append((shift.day, shift.kind))
        for doctor in served:
            days = [day for day, kind in served[doctor]]
            self.assertEqual(len(days), len(set(days)))
        self.assertFalse([day for day, kind in served["Adam"] if 7 <= day < 14])
        self.assertFalse([day for day, kind in served["Barbora"] if day in (0, 7, 14)])
        self.assertFalse([day for day, kind in served["Cyril"] if day < 14 and kind == "noční"])
        self.assertLessEqual(len(served["David"]), 8)
        gabriela_days = [day for day, kind in served["Gabriela"]]
        for day in range(25):
            self.assertFalse(all(day + i in gabriela_days for i in range(4)))
        for week in range(4):
            self.assertTrue([day for day, kind in served["Hana"]
                             if day // 7 == week and kind == "denní"])

    def test_why_adam_cannot_serve_on_monday(self):
        problem = load("vt2.json")
        empty_schedule = [[] for shift in problem.shifts]
        obstacles = find_obstacles(problem, empty_schedule, 0, ["Adam"])
        self.assertEqual(1, len(obstacles))
        self.assertIsInstance(obstacles[0], ForbiddenRule)

    def test_why_david_cannot_serve_with_eva(self):
        problem = load("vu3.json")
        schedule = next(find_schedules(problem, []))
        self.assertEqual([], find_broken_rules(schedule, problem))
        obstacles = find_obstacles(problem, schedule, 0, ["Barbora", "David"])
        self.assertIn(CompanionRule, [type(rule) for rule in obstacles])


if __name__ == "__main__":
    unittest.main()
