DOCTORS = ["Adam", "Barbora"]
SHIFTS = [("Po", "denní"), ("Po", "noční"), ("Út", "denní"), ("Út", "noční")]


def is_allowed(schedule, doctor):
    """
    Zjistí, zda lékař může dostat další volnou službu.
    :param schedule: seznam lékařů na už obsazených službách
    :param doctor: jméno lékaře, kterého chceme přidat
    :return: False, pokud lékař ten den už slouží, jinak True
    """
    next_day = SHIFTS[len(schedule)][0]
    for i in range(len(schedule)):
        if SHIFTS[i][0] == next_day and schedule[i] == doctor:
            return False
    return True


def find_schedules():
    """
    Najde všechny přípustné rozpisy.
    :return: generátor hotových rozpisů
    """
    stack = [[]]
    while len(stack) > 0:
        schedule = stack.pop()
        if len(schedule) == len(SHIFTS):
            yield schedule
        else:
            for doctor in DOCTORS:
                if is_allowed(schedule, doctor):
                    stack.append(schedule + [doctor])


def main():
    """Vypíše všechny rozpisy a jejich počet."""
    count = 0
    for schedule in find_schedules():
        count += 1
        print(f"Rozpis {count}: {schedule}")
    print(f"Celkem: {count}")


if __name__ == "__main__":
    main()
