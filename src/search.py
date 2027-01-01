"""Autor: Martin Veber, C4a, SPŠE Ječná. Použití AI je popsané v doc/dokumentace.md."""
def create_teams(doctors, size):
    """
    Vytvoří všechny skupiny lékařů, každou jen jednou.
    :param doctors: seznam jmen lékařů
    :param size: kolik lékařů má ve skupině být
    :return: seznam skupin, jména ve skupině jsou podle abecedy
    """
    teams = [[]]
    for i in range(size):
        longer_teams = []
        for team in teams:
            for doctor in doctors:
                if len(team) == 0 or doctor > team[-1]:
                    longer_teams.append(team + [doctor])
        teams = longer_teams
    return teams


def is_allowed(schedule, shifts, rules):
    """
    Zjistí, zda rozpis neporušuje žádné pravidlo.
    :param schedule: seznam skupin lékařů na už obsazených službách
    :param shifts: seznam všech služeb
    :param rules: seznam pravidel
    :return: True, pokud jsou splněna všechna pravidla
    """
    for rule in rules:
        if not rule.is_met(schedule, shifts):
            return False
    return True


def rate_team(team, schedule, kind, preferences):
    """
    Ohodnotí skupinu: dřívější služby body ubírají, splněné přání přidá, nesplněné ubere.
    :param team: skupina lékařů pro další službu
    :param schedule: dosavadní rozpis
    :param kind: "denní" nebo "noční"
    :param preferences: slovník, jméno lékaře a oblíbený druh služby
    :return: číslo, čím větší, tím vhodnější skupina
    """
    rating = 0
    for doctor in team:
        for earlier_team in schedule:
            if doctor in earlier_team:
                rating -= 1
        if doctor in preferences:
            rating += 1 if preferences[doctor] == kind else -1
    return rating


def extend_schedule(schedule, problem):
    """
    Obsadí další volnou službu všemi povolenými způsoby.
    :param schedule: seznam skupin lékařů na už obsazených službách
    :param problem: zadání
    :return: seznam o jednu službu delších rozpisů, při limitu je nejvhodnější poslední
    """
    longer_schedules = []
    for team in create_teams(problem.doctors, problem.shifts[len(schedule)].size):
        longer_schedule = schedule + [team]
        if is_allowed(longer_schedule, problem.shifts, problem.rules):
            longer_schedules.append(longer_schedule)
    if problem.limit is not None or problem.timeout is not None:
        kind = problem.shifts[len(schedule)].kind
        longer_schedules.sort(
            key=lambda longer: rate_team(longer[-1], schedule, kind, problem.preferences))
    return longer_schedules


def split_work(problem, wanted_tasks):
    """
    Rozdělí hledání na úlohy, každá úloha je jiný začátek rozpisu.
    :param problem: zadání
    :param wanted_tasks: kolik úloh má aspoň vzniknout, u malého zadání jich je míň
    :return: seznam začátků rozpisu
    """
    tasks = [[]]
    for shift in problem.shifts:
        if len(tasks) < wanted_tasks:
            longer_tasks = []
            for schedule in tasks:
                longer_tasks += extend_schedule(schedule, problem)
            tasks = longer_tasks
    return tasks


def find_schedules(problem, start, can_continue=lambda: True):
    """
    Najde všechny přípustné rozpisy, které mají zadaný začátek.
    :param problem: zadání
    :param start: začátek rozpisu, prázdný seznam znamená hledat vše
    :param can_continue: funkce volaná v každém kroku, při False hledání skončí
    :return: generátor hotových rozpisů
    """
    stack = [start]
    while len(stack) > 0 and can_continue():
        schedule = stack.pop()
        if len(schedule) == len(problem.shifts):
            yield schedule
        else:
            stack += extend_schedule(schedule, problem)
