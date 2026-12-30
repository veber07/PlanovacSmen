WEEKDAYS = ("Po", "Út", "St", "Čt", "Pá", "So", "Ne")
KINDS = ("denní", "noční")


class Shift:
    """Jedna služba, kterou musí někdo obsadit."""

    def __init__(self, day, kind, size):
        """
        Uloží, kdy služba je.
        :param day: pořadí dne, první den je 0 a je to pondělí
        :param kind: "denní" nebo "noční"
        :param size: kolik lékařů má na službě být
        """
        self.day = day
        self.kind = kind
        self.size = size
        self.weekday = WEEKDAYS[day % 7]
        self.week = day // 7 + 1

    def __str__(self):
        return f"{self.weekday} {self.kind}"


def create_shifts(number_of_days, staffing):
    """
    Vytvoří všechny služby v pořadí, jak jdou po sobě.
    :param number_of_days: počet plánovaných dní
    :param staffing: slovník, který pro každý druh služby a den v týdnu říká počet lékařů
    :return: seznam služeb
    """
    shifts = []
    for day in range(number_of_days):
        for kind in KINDS:
            weekday = WEEKDAYS[day % 7]
            shifts.append(Shift(day, kind, staffing[kind][weekday]))
    return shifts
