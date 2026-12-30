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


def find_broken_rules(schedule, problem):
    """
    Zkontroluje celý rozpis službu po službě.
    :param schedule: rozpis
    :param problem: zadání
    :return: seznam porušených pravidel
    """
    broken_rules = []
    for rule in problem.rules:
        for length in range(1, len(schedule) + 1):
            if not rule.is_met(schedule[:length], problem.shifts) and rule not in broken_rules:
                broken_rules.append(rule)
    return broken_rules


def find_obstacles(problem, schedule, index, team):
    """
    Zjistí, která pravidla by nově porušila změna jedné služby.
    :param problem: zadání
    :param schedule: původní rozpis
    :param index: pořadí měněné služby
    :param team: nová skupina na této službě
    :return: seznam pravidel, která před změnou porušená nebyla
    """
    changed_schedule = list(schedule)
    changed_schedule[index] = team
    broken_before = find_broken_rules(schedule, problem)
    return [rule for rule in find_broken_rules(changed_schedule, problem) if rule not in broken_before]
