from shift import KINDS, WEEKDAYS


def have_common_doctor(first_team, second_team):
    """
    Zjistí, zda je některý lékař v obou skupinách.
    :param first_team: seznam jmen
    :param second_team: seznam jmen
    :return: True, pokud mají skupiny společného lékaře
    """
    for doctor in first_team:
        if doctor in second_team:
            return True
    return False


class RuleInterface:
    """Každé pravidlo umí říct, zda je v pořádku poslední přidaná služba."""

    def is_met(self, schedule, shifts):
        """
        Zkontroluje poslední přidanou službu.
        :param schedule: seznam skupin lékařů na už obsazených službách
        :param shifts: seznam všech služeb
        :return: True, pokud pravidlo není porušené
        """
        raise NotImplementedError("Pravidlo musí mít metodu is_met")


class ForbiddenRule(RuleInterface):
    """Lékař nesmí sloužit v některé dny na některých druzích služeb."""

    def __init__(self, doctor, weekdays=WEEKDAYS, kinds=KINDS):
        self.doctor = doctor
        self.weekdays = weekdays
        self.kinds = kinds

    def is_met(self, schedule, shifts):
        shift = shifts[len(schedule) - 1]
        is_forbidden = shift.weekday in self.weekdays and shift.kind in self.kinds
        return not (self.doctor in schedule[-1] and is_forbidden)


class OneShiftPerDayRule(RuleInterface):
    """Nikdo nesmí mít dvě služby v jednom dni."""

    def is_met(self, schedule, shifts):
        last = len(schedule) - 1
        for i in range(last):
            if shifts[i].day == shifts[last].day and have_common_doctor(schedule[i], schedule[last]):
                return False
        return True


class AfterNightRule(RuleInterface):
    """Po noční nesmí lékař další den na zadaný druh služby."""

    def __init__(self, doctors, forbidden_kind):
        self.doctors = doctors
        self.forbidden_kind = forbidden_kind

    def is_met(self, schedule, shifts):
        last = len(schedule) - 1
        if shifts[last].kind != self.forbidden_kind:
            return True
        for i in range(last):
            if shifts[i].kind == "noční" and shifts[i].day == shifts[last].day - 1:
                for doctor in self.doctors:
                    if doctor in schedule[i] and doctor in schedule[last]:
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
            if shifts[i].week == week and self.doctor in schedule[i]:
                served += 1
        is_week_finished = len(schedule) == len(shifts) or shifts[len(schedule)].week != week
        if is_week_finished and served < self.minimum:
            return False
        return served <= self.maximum


class ApartRule(RuleInterface):
    """Dva lékaři nesmějí být spolu na jedné službě."""

    def __init__(self, first_doctor, second_doctor):
        self.first_doctor = first_doctor
        self.second_doctor = second_doctor

    def is_met(self, schedule, shifts):
        return not (self.first_doctor in schedule[-1] and self.second_doctor in schedule[-1])


class CompanionRule(RuleInterface):
    """Lékař smí sloužit jen s někým ze zadaných kolegů."""

    def __init__(self, doctor, companions):
        self.doctor = doctor
        self.companions = companions

    def is_met(self, schedule, shifts):
        if self.doctor not in schedule[-1]:
            return True
        return have_common_doctor(self.companions, schedule[-1])


class QualificationRule(RuleInterface):
    """Na každé službě musí být aspoň jeden lékař se zadanou atestací."""

    def __init__(self, qualified_doctors):
        self.qualified_doctors = qualified_doctors

    def is_met(self, schedule, shifts):
        return have_common_doctor(self.qualified_doctors, schedule[-1])
