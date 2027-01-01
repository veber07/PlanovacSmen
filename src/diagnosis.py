"""Autor: Martin Veber, C4a, SPŠE Ječná. Použití AI je popsané v doc/dokumentace.md."""
from rules import CountRule, ForbiddenRule, OneShiftPerDayRule
from search import create_teams, is_allowed


def find_contradiction(problem):
    """
    Rychle hledá důvod, proč rozpis neexistuje. Nenajde úplně všechny.
    :param problem: zadání
    :return: text důvodu, nebo None
    """
    for i in range(0, len(problem.shifts), 2):
        if not is_day_possible(problem, problem.shifts[i:i + 2]):
            return f"Nejde obsadit den {problem.shifts[i].day}, {problem.shifts[i].weekday}"
    for rule in problem.rules:
        if isinstance(rule, CountRule) and not is_minimum_possible(problem, rule):
            return f"Nejde splnit: {rule}"
    return None


def is_day_possible(problem, day_shifts):
    """
    Zkusí obsadit jeden den bez ohledu na ostatní dny a na počty služeb.
    :param problem: zadání
    :param day_shifts: denní a noční služba toho dne
    :return: True, pokud to jde
    """
    rules = [rule for rule in problem.rules if not isinstance(rule, CountRule)]
    for day_team in create_teams(problem.doctors, day_shifts[0].size):
        if is_allowed([day_team], day_shifts, rules):
            for night_team in create_teams(problem.doctors, day_shifts[1].size):
                if is_allowed([day_team, night_team], day_shifts, rules):
                    return True
    return False


def is_minimum_possible(problem, count_rule):
    """
    Porovná povinné minimum s počtem služeb, na které lékař vůbec smí.
    :param problem: zadání
    :param count_rule: pravidlo o počtu služeb
    :return: False, pokud minimum určitě splnit nejde
    """
    forbidden = [rule for rule in problem.rules if isinstance(rule, ForbiddenRule)]
    has_one_per_day = len([rule for rule in problem.rules if isinstance(rule, OneShiftPerDayRule)]) > 0
    possible = {}
    for shift in problem.shifts:
        period = shift.week if count_rule.every_week else "období"
        possible.setdefault(period, set())
        if (shift.size > 0 and shift.kind in count_rule.kinds
                and is_allowed([[count_rule.doctor]], [shift], forbidden)):
            possible[period].add(shift.day if has_one_per_day else shift)
    for period in possible:
        if len(possible[period]) < count_rule.minimum:
            return False
    return True


def find_obstacles(problem, schedule, index, team):
    """
    Zjistí, která pravidla by porušila změna jedné služby v hotovém rozpisu.
    :param problem: zadání
    :param schedule: rozpis, který žádné pravidlo neporušuje
    :param index: pořadí měněné služby
    :param team: nová skupina na této službě
    :return: seznam porušených pravidel
    """
    changed = list(schedule)
    changed[index] = team
    obstacles = []
    for rule in problem.rules:
        results = [rule.is_met(changed[:length], problem.shifts) for length in range(1, len(changed) + 1)]
        if False in results:
            obstacles.append(rule)
    return obstacles
