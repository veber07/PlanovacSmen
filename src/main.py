from rules import (AfterNightRule, ApartRule, CompanionRule, ForbiddenRule,
                   OneShiftPerDayRule, QualificationRule)
from search import find_schedules
from shift import KINDS, WEEKDAYS, create_shifts

LIMIT = 10
DOCTORS = ["Adam", "Barbora", "Cyril", "David", "Eva", "Filip", "Gabriela", "Hana"]
RULES = [
    QualificationRule(["Adam", "Barbora", "Cyril", "Gabriela"]),
    OneShiftPerDayRule(),
    CompanionRule("David", ["Adam", "Gabriela"]),
    ApartRule("Barbora", "Cyril"),
    ForbiddenRule("Eva", ["Út", "Čt"], KINDS),
    ForbiddenRule("Filip", ["So", "Ne"], KINDS),
    AfterNightRule(["Gabriela"], "noční"),
    ForbiddenRule("Hana", WEEKDAYS, ["noční"]),
]


def main():
    """Najde a vypíše deset rozpisů pro VU3."""
    shifts = create_shifts(7, 2)
    count = 0
    for schedule in find_schedules(DOCTORS, shifts, RULES):
        count += 1
        print(f"\nRozpis {count}")
        for i in range(len(shifts)):
            print(f"{shifts[i]}: {', '.join(schedule[i])}")
        if count == LIMIT:
            break
    print(f"\nCelkem: {count}")


if __name__ == "__main__":
    main()
