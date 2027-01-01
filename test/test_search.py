"""Autor: Martin Veber, C4a, SPŠE Ječná. Použití AI je popsané v doc/dokumentace.md."""
import os
import sys
import tempfile
import unittest

FOLDER = os.path.dirname(__file__)
sys.path.append(os.path.join(FOLDER, "..", "src"))

from config import ConfigError, Problem, load_problem
from diagnosis import find_contradiction, find_obstacles
from menu import simplify
from search import create_teams, find_schedules, split_work

ONE_PER_DAY = {"rule": "one_shift_per_day"}


def create_problem(days, size, doctors, rules, first_weekday="Po"):
    """
    Připraví malé zadání, které hledá všechny rozpisy.
    :return: objekt Problem
    """
    return Problem({"days": days, "first_weekday": first_weekday, "limit": None, "timeout": None,
                    "processes": 1, "doctors": {doctor: [] for doctor in doctors},
                    "staffing": [{"kind": "denní", "size": size}, {"kind": "noční", "size": size}],
                    "rules": rules})


def load(name):
    """
    Načte zadání ze složky config.
    :return: objekt Problem
    """
    return load_problem(os.path.join(FOLDER, "..", "config", name + ".json"))


def count(problem):
    """
    Spočítá všechny přípustné rozpisy.
    :return: počet rozpisů
    """
    return len(list(find_schedules(problem, [])))


class TestSearch(unittest.TestCase):

    def test_team_order_does_not_matter(self):
        self.assertEqual([["Adam", "David"], ["Adam", "Eva"], ["David", "Eva"]],
                         create_teams(["Adam", "David", "Eva"], 2))

    def test_vo1_has_four_schedules(self):
        self.assertEqual(4, count(load("vo1")))

    def test_vt2_first_four_days(self):
        problem = load("vt2")
        problem.shifts = problem.shifts[:8]
        self.assertEqual(7612, count(problem))

    def test_vu3_first_two_days(self):
        problem = load("vu3")
        problem.limit = None
        problem.shifts = problem.shifts[:4]
        self.assertEqual(8550, count(problem))

    def test_rest_after_night(self):
        rule = {"rule": "after_night", "doctors": ["Adam", "Eva"], "forbidden_kind": "denní"}
        self.assertEqual(2, count(create_problem(2, 1, ["Adam", "Eva"], [ONE_PER_DAY, rule])))

    def test_consecutive_days(self):
        rule = {"rule": "consecutive_days", "doctor": "Adam", "maximum": 2}
        self.assertEqual(4, count(create_problem(2, 1, ["Adam", "Eva"], [ONE_PER_DAY, rule])))
        self.assertEqual(0, count(create_problem(3, 1, ["Adam", "Eva"], [ONE_PER_DAY, rule])))

    def test_split_work_loses_and_repeats_nothing(self):
        problem = create_problem(3, 1, ["Adam", "Barbora", "Cyril"], [ONE_PER_DAY])
        together = [str(schedule) for schedule in find_schedules(problem, [])]
        divided = []
        for start in split_work(problem, 10):
            divided += [str(schedule) for schedule in find_schedules(problem, start)]
        self.assertEqual(216, len(together))
        self.assertEqual(sorted(together), sorted(divided))

    def test_o4v_schedule_meets_assignment(self):
        problem = load("o4v")
        schedule = next(find_schedules(problem, []))
        served = {doctor: [] for doctor in problem.doctors}
        for i in range(len(schedule)):
            day = i // 2
            is_night = i % 2 == 1
            is_weekend = day % 7 >= 5
            self.assertEqual(2 if is_night or is_weekend else 3, len(schedule[i]))
            self.assertFalse("Eva" in schedule[i] and "Filip" in schedule[i] and not is_weekend)
            self.assertFalse("Cyril" in schedule[i] and is_night and day < 14)
            for doctor in schedule[i]:
                self.assertNotIn(day, served[doctor])
                served[doctor].append(day)
        self.assertFalse([day for day in served["Adam"] if 7 <= day < 14])
        self.assertFalse([day for day in served["Barbora"] if day in (0, 7, 14)])
        self.assertLessEqual(len(served["David"]), 8)
        for day in range(25):
            self.assertFalse(all([day + i in served["Gabriela"] for i in range(4)]))
        for week in range(4):
            day_shifts = [schedule[(week * 7 + day) * 2] for day in range(7)]
            self.assertTrue([team for team in day_shifts if "Hana" in team])


class TestConfig(unittest.TestCase):

    def test_period_can_start_on_wednesday(self):
        shifts = create_problem(6, 1, ["Adam"], [], "St").shifts
        self.assertEqual(("St", 1), (shifts[0].weekday, shifts[0].week))
        self.assertEqual(("Po", 2), (shifts[10].weekday, shifts[10].week))

    def test_mistakes_are_reported(self):
        for rule in ({"rule": "forbidden", "doctor": "Adma"},
                     {"rule": "forbidden", "doktor": "Adam"},
                     {"rule": "forbidden", "doctor": "Adam", "weeks": [2]},
                     {"rule": "forbiden", "doctor": "Adam"},
                     {"rule": "count", "doctor": "Adam", "every_week": True, "minimum": "2"}):
            with self.assertRaises((ConfigError, TypeError)):
                create_problem(7, 1, ["Adam"], [rule])
        with self.assertRaises(ConfigError):
            load("neexistuje")

    def test_damaged_files_are_reported(self):
        path = os.path.join(tempfile.mkdtemp(), "zadani.json")
        for content in (b"", b"[]", b'{"doctors": "\xe8"}'):
            with open(path, "wb") as file:
                file.write(content)
            with self.assertRaises(ConfigError):
                load_problem(path)


class TestMenu(unittest.TestCase):

    def test_case_and_accents_do_not_matter(self):
        for text in ("noční", "nocni", "nocní", "NOČNÍ", "Nočni"):
            self.assertEqual("nocni", simplify(text))


class TestDiagnosis(unittest.TestCase):

    def test_r5x_has_impossible_friday(self):
        self.assertIn("den 5, Pá", find_contradiction(load("r5x")))

    def test_solvable_problems_pass(self):
        for name in ("vo1", "vt2", "vu3", "o4v"):
            self.assertIsNone(find_contradiction(load(name)))

    def test_impossible_minimum(self):
        rules = [ONE_PER_DAY,
                 {"rule": "forbidden", "doctor": "Adam", "weekdays": ["Po", "Út", "St", "Čt", "Pá"]},
                 {"rule": "count", "doctor": "Adam", "every_week": True, "minimum": 3}]
        self.assertIn("Adam", find_contradiction(create_problem(7, 1, ["Adam", "Eva", "Ivan"], rules)))
        rules[2]["minimum"] = 2
        self.assertIsNone(find_contradiction(create_problem(7, 1, ["Adam", "Eva", "Ivan"], rules)))

    def test_shift_without_doctors_needs_no_qualification(self):
        problem = create_problem(1, 0, ["Adam"], [{"rule": "qualification", "qualification": "x"}])
        self.assertIsNone(find_contradiction(problem))

    def test_why_david_cannot_serve_with_barbora(self):
        problem = load("vu3")
        schedule = next(find_schedules(problem, []))
        self.assertEqual([], find_obstacles(problem, schedule, 0, schedule[0]))
        obstacles = [str(rule) for rule in find_obstacles(problem, schedule, 0, ["Barbora", "David"])]
        self.assertIn("David smí sloužit jen s někým z: Adam, Gabriela", obstacles)


if __name__ == "__main__":
    unittest.main()
