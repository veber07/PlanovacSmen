import os

from shift import KINDS

RESULTS_FOLDER = os.path.join(os.path.dirname(__file__), "..", "results")


def format_schedule(problem, schedule):
    """
    Připraví rozpis tak, aby mu rozuměl i lékař.
    :param problem: zadání
    :param schedule: seznam skupin lékařů
    :return: text s tabulkou dnů a počty služeb každého lékaře
    """
    lines = []
    for i in range(len(problem.shifts)):
        shift = problem.shifts[i]
        if shift.kind == KINDS[0]:
            lines.append(f"{shift.week}. týden, {shift.weekday} (den {shift.day + 1})")
        lines.append(f"   {shift.kind}: {', '.join(schedule[i])}")
    lines.append("Počty služeb:")
    for doctor in problem.doctors:
        counts = []
        for kind in KINDS:
            count = 0
            for i in range(len(problem.shifts)):
                if problem.shifts[i].kind == kind and doctor in schedule[i]:
                    count += 1
            counts.append(f"{kind} {count}")
        lines.append(f"   {doctor}: {', '.join(counts)}")
    return "\n".join(lines)


def save_schedules(problem, schedules, name):
    """
    Uloží rozpisy do textového souboru.
    :param problem: zadání
    :param schedules: seznam nalezených rozpisů
    :param name: název souboru bez přípony
    :return: cesta k souboru
    """
    os.makedirs(RESULTS_FOLDER, exist_ok=True)
    path = os.path.abspath(os.path.join(RESULTS_FOLDER, name + ".txt"))
    with open(path, "w", encoding="utf-8") as file:
        for i in range(len(schedules)):
            file.write(f"ROZPIS {i + 1}\n{format_schedule(problem, schedules[i])}\n\n")
    return path
