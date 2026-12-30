import os
import sys
import unittest

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "src"))

from config import Problem
from rules import (AfterNightRule, CompanionRule, ConsecutiveDaysRule, CountRule,
                   ForbiddenRule, OneShiftPerDayRule, QualificationRule)
from search import create_teams, find_schedules, split_work
from shift import KINDS, WEEKDAYS, create_shifts


def same_staffing(size):
    """
    Připraví stejný počet lékařů pro všechny služby.
    :return: slovník staffing[druh služby][den v týdnu]
    """
    return {kind: {weekday: size for weekday in WEEKDAYS} for kind in KINDS}


def count_schedules(doctors, shifts, rules):
    """
    Spočítá všechny přípustné rozpisy.
    :return: počet rozpisů
    """
    return len(list(find_schedules(Problem(doctors, shifts, rules, None, None, 1, {}), [])))


class TestSearch(unittest.TestCase):

    def test_team_order_does_not_matter(self):
        teams = create_teams(["David", "Adam", "Eva"], 2)
        self.assertEqual(3, len(teams))
        self.assertIn(["Adam", "David"], teams)
        self.assertNotIn(["David", "Adam"], teams)

    def test_vo1_has_four_schedules(self):
        shifts = create_shifts(2, same_staffing(1))
        self.assertEqual(4, count_schedules(["Adam", "Barbora"], shifts, [OneShiftPerDayRule()]))

    def test_rest_after_night(self):
        doctors = ["Adam", "Barbora"]
        rules = [OneShiftPerDayRule(), AfterNightRule(doctors, "denní")]
        self.assertEqual(2, count_schedules(doctors, create_shifts(2, same_staffing(1)), rules))

    def test_vt2_first_four_days(self):
        doctors = ["Adam", "Barbora", "Cyril", "David", "Eva"]
        rules = [ForbiddenRule("Adam", ["Po", "St"], KINDS),
                 ForbiddenRule("Barbora", ["So", "Ne"], KINDS),
                 ForbiddenRule("Cyril", WEEKDAYS, ["denní"]),
                 CountRule("David", True, minimum=2), CountRule("Eva", True, maximum=3),
                 OneShiftPerDayRule(), AfterNightRule(doctors, "denní")]
        self.assertEqual(7612, count_schedules(doctors, create_shifts(4, same_staffing(1)), rules))

    def test_companion(self):
        rules = [CompanionRule("David", ["Adam"])]
        shifts = create_shifts(1, same_staffing(2))
        problem = Problem(["Adam", "Barbora", "David"], shifts, rules, None, None, 1, {})
        for schedule in find_schedules(problem, []):
            self.assertNotIn(["Barbora", "David"], schedule)

    def test_too_few_doctors_have_no_schedule(self):
        rules = [OneShiftPerDayRule()]
        self.assertEqual(0, count_schedules(["Adam", "Barbora", "Cyril"], create_shifts(1, same_staffing(2)), rules))

    def test_shift_without_doctors_needs_no_qualification(self):
        shifts = create_shifts(1, {"denní": {"Po": 1}, "noční": {"Po": 0}})
        self.assertEqual(1, count_schedules(["Adam", "Eva"], shifts, [QualificationRule(["Eva"])]))

    def test_consecutive_days(self):
        rules = [OneShiftPerDayRule(), ConsecutiveDaysRule("Adam", 2)]
        self.assertEqual(0, count_schedules(["Adam", "Eva"], create_shifts(3, same_staffing(1)), rules))
        self.assertEqual(4, count_schedules(["Adam", "Eva"], create_shifts(2, same_staffing(1)), rules))

    def test_split_work_loses_and_repeats_nothing(self):
        shifts = create_shifts(3, same_staffing(1))
        problem = Problem(["Adam", "Barbora", "Cyril"], shifts, [OneShiftPerDayRule()], None, None, 1, {})
        together = [str(schedule) for schedule in find_schedules(problem, [])]
        divided = []
        for start in split_work(problem, 10):
            divided += [str(schedule) for schedule in find_schedules(problem, start)]
        self.assertEqual(216, len(together))
        self.assertEqual(sorted(together), sorted(divided))


if __name__ == "__main__":
    unittest.main()
