import os

from config import ConfigError, load_problem
from search import find_schedules

CONFIG_FOLDER = os.path.join(os.path.dirname(__file__), "..", "config")
SHOWN_SCHEDULES = 10


def ask_for_problem():
    """
    Ptá se na název souboru, dokud se zadání nepodaří načíst.
    :return: objekt Problem
    """
    while True:
        name = input("Název zadání (například vo1): ")
        try:
            return load_problem(os.path.join(CONFIG_FOLDER, name + ".json"))
        except ConfigError as error:
            print(f"Chyba: {error}")


def main():
    """Načte zadání, najde rozpisy a vypíše je."""
    problem = ask_for_problem()
    count = 0
    for schedule in find_schedules(problem.doctors, problem.shifts, problem.rules):
        count += 1
        if count <= SHOWN_SCHEDULES:
            print(f"\nRozpis {count}")
            for i in range(len(problem.shifts)):
                print(f"{problem.shifts[i]}: {', '.join(schedule[i])}")
        if count == problem.limit:
            break
    print(f"\nCelkem: {count}")


if __name__ == "__main__":
    main()
