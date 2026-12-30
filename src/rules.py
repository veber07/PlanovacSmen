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
    """Lékař nesmí sloužit v některé dny, druhy služeb a týdny."""

    def __init__(self, doctor, weekdays=WEEKDAYS, kinds=KINDS, weeks=None):
        self.doctor = doctor
        self.weekdays = weekdays
        self.kinds = kinds
        self.weeks = weeks

    def is_met(self, schedule, shifts):
        shift = shifts[len(schedule) - 1]
        is_forbidden = (shift.weekday in self.weekdays and shift.kind in self.kinds
                        and (self.weeks is None or shift.week in self.weeks))
        return not (self.doctor in schedule[-1] and is_forbidden)

    def __str__(self):
        text = f"{self.doctor} nesmí sloužit: {', '.join(self.weekdays)}, {' i '.join(self.kinds)}"
        if self.weeks is not None:
            text += f", jen týdny {self.weeks}"
        return text


class OneShiftPerDayRule(RuleInterface):
    """Nikdo nesmí mít dvě služby v jednom dni."""

    def is_met(self, schedule, shifts):
        last = len(schedule) - 1
        for i in range(last):
            if shifts[i].day == shifts[last].day and have_common_doctor(schedule[i], schedule[last]):
                return False
        return True

    def __str__(self):
        return "Nikdo nesmí mít dvě služby v jednom dni"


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

    def __str__(self):
        return f"Po noční nesmí být další den {self.forbidden_kind}: {', '.join(self.doctors)}"


class CountRule(RuleInterface):
    """Lékař musí mít od minima do maxima služeb v každém týdnu, nebo za celé období."""

    def __init__(self, doctor, every_week, minimum=0, maximum=None, kinds=KINDS):
        self.doctor = doctor
        self.every_week = every_week
        self.minimum = minimum
        self.maximum = maximum
        self.kinds = kinds

    def is_met(self, schedule, shifts):
        week = shifts[len(schedule) - 1].week
        served = 0
        remaining = 0
        for i in range(len(shifts)):
            is_counted = shifts[i].week == week or not self.every_week
            if is_counted and shifts[i].kind in self.kinds:
                if i >= len(schedule):
                    remaining += 1
                elif self.doctor in schedule[i]:
                    served += 1
        if self.maximum is not None and served > self.maximum:
            return False
        return served + remaining >= self.minimum

    def __str__(self):
        period = "každý týden" if self.every_week else "za celé období"
        text = f"{self.doctor} musí mít {period} aspoň {self.minimum}"
        if self.maximum is not None:
            text += f" a nejvýš {self.maximum}"
        return f"{text} služeb ({' i '.join(self.kinds)})"


class ConsecutiveDaysRule(RuleInterface):
    """Lékař nesmí pracovat víc než zadaný počet dní za sebou."""

    def __init__(self, doctor, maximum):
        self.doctor = doctor
        self.maximum = maximum

    def is_met(self, schedule, shifts):
        if self.doctor not in schedule[-1]:
            return True
        working_days = [shifts[i].day for i in range(len(schedule)) if self.doctor in schedule[i]]
        day = shifts[len(schedule) - 1].day
        days_in_row = 0
        while day in working_days:
            days_in_row += 1
            day -= 1
        return days_in_row <= self.maximum

    def __str__(self):
        return f"{self.doctor} smí pracovat nejvýš {self.maximum} dny za sebou"


class ApartRule(RuleInterface):
    """Dva lékaři nesmějí být v zadané dny spolu na jedné službě."""

    def __init__(self, first_doctor, second_doctor, weekdays=WEEKDAYS):
        self.first_doctor = first_doctor
        self.second_doctor = second_doctor
        self.weekdays = weekdays

    def is_met(self, schedule, shifts):
        are_together = self.first_doctor in schedule[-1] and self.second_doctor in schedule[-1]
        return not (are_together and shifts[len(schedule) - 1].weekday in self.weekdays)

    def __str__(self):
        return (f"{self.first_doctor} a {self.second_doctor} nesmějí sloužit spolu: "
                f"{', '.join(self.weekdays)}")


class CompanionRule(RuleInterface):
    """Lékař smí sloužit jen s někým ze zadaných kolegů."""

    def __init__(self, doctor, companions):
        self.doctor = doctor
        self.companions = companions

    def is_met(self, schedule, shifts):
        if self.doctor not in schedule[-1]:
            return True
        return have_common_doctor(self.companions, schedule[-1])

    def __str__(self):
        return f"{self.doctor} smí sloužit jen s někým z: {', '.join(self.companions)}"


class QualificationRule(RuleInterface):
    """Na službě musí být aspoň zadaný počet lékařů s atestací."""

    def __init__(self, qualified_doctors, minimum=1, kinds=KINDS):
        self.qualified_doctors = qualified_doctors
        self.minimum = minimum
        self.kinds = kinds

    def is_met(self, schedule, shifts):
        if len(schedule[-1]) == 0 or shifts[len(schedule) - 1].kind not in self.kinds:
            return True
        count = 0
        for doctor in schedule[-1]:
            if doctor in self.qualified_doctors:
                count += 1
        return count >= self.minimum

    def __str__(self):
        return (f"Na službě ({' i '.join(self.kinds)}) musí být aspoň {self.minimum} z: "
                f"{', '.join(self.qualified_doctors)}")
