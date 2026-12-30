import os

RESULTS_FOLDER = os.path.join(os.path.dirname(__file__), "..", "results")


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
        lines.append(f"{problem.shifts[i]}: {', '.join(schedule[i])}")
        for doctor in schedule[i]:
            served[doctor].append(problem.shifts[i].kind)
    for doctor in served:
        lines.append(f"{doctor}: denních {served[doctor].count('denní')}, "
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
            file.write(f"ROZPIS {i + 1}\n{format_schedule(problem, schedules[i])}\n\n")
    return path
