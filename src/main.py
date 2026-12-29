from rules import ForbiddenRule, OneShiftPerDayRule, RestAfterNightRule, WeeklyCountRule
from search import find_schedules
from shift import KINDS, WEEKDAYS, create_shifts

DOCTORS = ["Adam", "Barbora", "Cyril", "David", "Eva"]
RULES = [
    ForbiddenRule("Adam", ["Po", "St"], KINDS),
    ForbiddenRule("Barbora", ["So", "Ne"], KINDS),
    ForbiddenRule("Cyril", WEEKDAYS, ["denní"]),
    WeeklyCountRule("David", 2, 14),
    WeeklyCountRule("Eva", 0, 3),
    OneShiftPerDayRule(),
    RestAfterNightRule(),
]


def main():
    """Spočítá rozpisy pro VT2 a první z nich vypíše."""
    shifts = create_shifts(7)
    count = 0
    for schedule in find_schedules(DOCTORS, shifts, RULES):
        count += 1
        if count == 1:
            for i in range(len(shifts)):
                print(f"{shifts[i]}: {schedule[i]}")
    print(f"Celkem: {count}")


if __name__ == "__main__":
    main()
