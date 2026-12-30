from config import Problem
from rules import CountRule
from search import find_schedules


def find_impossible_day(problem):
    """
    Zkusí obsadit každý den samostatně, bez ohledu na ostatní dny.
    Počty služeb za týden nebo období se vynechají, protože jeden den je nemůže splnit.
    :param problem: zadání
    :return: služba, kterou začíná neobsaditelný den, nebo None
    """
    rules = [rule for rule in problem.rules if not isinstance(rule, CountRule)]
    for shift in problem.shifts:
        day_shifts = [other for other in problem.shifts if other.day == shift.day]
        day_problem = Problem(problem.doctors, day_shifts, rules, None, None, 1, {})
        if next(find_schedules(day_problem, []), None) is None:
            return shift
    return None
