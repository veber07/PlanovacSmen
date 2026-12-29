import os

from computation import Computation
from config import ConfigError, load_problem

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
    """Načte zadání, spustí výpočet a vypíše první rozpisy."""
    problem = ask_for_problem()
    computation = Computation(problem)
    computation.start()
    computation.wait()
    for schedule in computation.schedules[:SHOWN_SCHEDULES]:
        print()
        for i in range(len(problem.shifts)):
            print(f"{problem.shifts[i]}: {', '.join(schedule[i])}")
    print(f"\nCelkem: {computation.found.value}")


if __name__ == "__main__":
    main()
