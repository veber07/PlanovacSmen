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


def find_schedules(doctors, shifts, rules):
    """
    Najde všechny přípustné rozpisy.
    :param doctors: seznam jmen lékařů
    :param shifts: seznam všech služeb
    :param rules: seznam pravidel
    :return: generátor hotových rozpisů
    """
    stack = [[]]
    while len(stack) > 0:
        schedule = stack.pop()
        if len(schedule) == len(shifts):
            yield schedule
        else:
            for team in create_teams(doctors, shifts[len(schedule)].size):
                longer_schedule = schedule + [team]
                if is_allowed(longer_schedule, shifts, rules):
                    stack.append(longer_schedule)
