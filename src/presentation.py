"""Autor: Martin Veber, C4a, SPŠE Ječná. Použití AI je popsané v doc/dokumentace.md."""
import os

RESULTS_FOLDER = os.path.join(os.path.dirname(__file__), "..", "results")
LINE = "-" * 60


def format_schedule(problem, schedule):
    """
    Připraví rozpis tak, aby mu rozuměl i lékař.
    :param problem: zadání
    :param schedule: seznam skupin lékařů
    :return: text se službami a počty služeb každého lékaře
    """
    lines = []
    served = {doctor: [] for doctor in problem.doctors}
    for i in range(len(problem.shifts)):
        shift = problem.shifts[i]
        if shift.kind == "denní":
            lines.append(f"{LINE}\n{shift.weekday} (den {shift.day}, týden {shift.week})")
        lines.append(f"  {shift.kind}: {', '.join(schedule[i]) or 'nikdo'}")
        for doctor in schedule[i]:
            served[doctor].append(shift.kind)
    lines.append(f"{LINE}\nKolik má kdo služeb")
    for doctor in served:
        lines.append(f"  {doctor}: denních {served[doctor].count('denní')}, "
                     f"nočních {served[doctor].count('noční')}")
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
    path = os.path.join(RESULTS_FOLDER, name + ".txt")
    with open(path, "w", encoding="utf-8") as file:
        for i in range(len(schedules)):
            file.write(f"ROZPIS {i + 1}\n{format_schedule(problem, schedules[i])}\n\n\n")
    return os.path.abspath(path)
