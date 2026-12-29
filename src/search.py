def is_allowed(schedule, shifts, rules):
    """
    Zjistí, zda rozpis neporušuje žádné pravidlo.
    :param schedule: seznam lékařů na už obsazených službách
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
            for doctor in doctors:
                longer_schedule = schedule + [doctor]
                if is_allowed(longer_schedule, shifts, rules):
                    stack.append(longer_schedule)
