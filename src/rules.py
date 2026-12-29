class RuleInterface:
    """Každé pravidlo umí říct, zda je v pořádku poslední přidaná služba."""

    def is_met(self, schedule, shifts):
        """
        Zkontroluje poslední přidanou službu.
        :param schedule: seznam lékařů na už obsazených službách
        :param shifts: seznam všech služeb
        :return: True, pokud pravidlo není porušené
        """
        raise NotImplementedError("Pravidlo musí mít metodu is_met")


class ForbiddenRule(RuleInterface):
    """Lékař nesmí sloužit v některé dny na některých druzích služeb."""

    def __init__(self, doctor, weekdays, kinds):
        self.doctor = doctor
        self.weekdays = weekdays
        self.kinds = kinds

    def is_met(self, schedule, shifts):
        shift = shifts[len(schedule) - 1]
        is_forbidden = shift.weekday in self.weekdays and shift.kind in self.kinds
        return not (schedule[-1] == self.doctor and is_forbidden)


class OneShiftPerDayRule(RuleInterface):
    """Nikdo nesmí mít dvě služby v jednom dni."""

    def is_met(self, schedule, shifts):
        last = len(schedule) - 1
        for i in range(last):
            if shifts[i].day == shifts[last].day and schedule[i] == schedule[last]:
                return False
        return True


class RestAfterNightRule(RuleInterface):
    """Po noční nesmí lékař další den na denní."""

    def is_met(self, schedule, shifts):
        last = len(schedule) - 1
        if shifts[last].kind != "denní":
            return True
        for i in range(last):
            is_night_before = shifts[i].kind == "noční" and shifts[i].day == shifts[last].day - 1
            if is_night_before and schedule[i] == schedule[last]:
                return False
        return True


class WeeklyCountRule(RuleInterface):
    """Lékař musí mít v každém týdnu počet služeb od minima do maxima."""

    def __init__(self, doctor, minimum, maximum):
        self.doctor = doctor
        self.minimum = minimum
        self.maximum = maximum

    def is_met(self, schedule, shifts):
        week = shifts[len(schedule) - 1].week
        served = 0
        for i in range(len(schedule)):
            if shifts[i].week == week and schedule[i] == self.doctor:
                served += 1
        is_week_finished = len(schedule) == len(shifts) or shifts[len(schedule)].week != week
        if is_week_finished and served < self.minimum:
            return False
        return served <= self.maximum
