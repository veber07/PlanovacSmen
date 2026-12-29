WEEKDAYS = ["Po", "Út", "St", "Čt", "Pá", "So", "Ne"]
KINDS = ["denní", "noční"]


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
        self.week = day // 7

    def __str__(self):
        return f"{self.weekday} {self.kind}"


def create_shifts(number_of_days, size):
    """
    Vytvoří všechny služby v pořadí, jak jdou po sobě.
    :param number_of_days: počet plánovaných dní
    :param size: kolik lékařů má být na každé službě
    :return: seznam služeb
    """
    shifts = []
    for day in range(number_of_days):
        for kind in KINDS:
            shifts.append(Shift(day, kind, size))
    return shifts
