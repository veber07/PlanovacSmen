"""Autor: Martin Veber, C4a, SPŠE Ječná. Použití AI je popsané v doc/dokumentace.md."""
WEEKDAYS = ("Po", "Út", "St", "Čt", "Pá", "So", "Ne")
KINDS = ("denní", "noční")


class Shift:
    """Jedna služba, kterou musí někdo obsadit."""

    def __init__(self, day, kind, first_weekday):
        """
        Uloží, kdy služba je.
        :param day: pořadí dne, první den je 1
        :param kind: "denní" nebo "noční"
        :param first_weekday: den v týdnu, kterým období začíná
        """
        days_from_monday = WEEKDAYS.index(first_weekday) + day - 1
        self.day = day
        self.kind = kind
        self.weekday = WEEKDAYS[days_from_monday % 7]
        self.week = days_from_monday // 7 + 1
        self.size = 0

    def __str__(self):
        return f"{self.weekday} (den {self.day}, týden {self.week}) {self.kind}"
