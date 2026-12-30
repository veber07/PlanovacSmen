import os
from datetime import datetime
from multiprocessing import current_process
from threading import current_thread

LOGS_FOLDER = os.path.join(os.path.dirname(__file__), "..", "logs")


def create_log_folder():
    """
    Vytvoří složku pro deník jednoho výpočtu.
    :return: cesta ke složce, její název je čas a číslo procesu
    """
    time = datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
    folder = os.path.join(LOGS_FOLDER, f"{time}_{os.getpid()}")
    os.makedirs(folder)
    return folder


def write_log(folder, text):
    """
    Zapíše událost na disk, každé vlákno každého procesu má vlastní soubor.
    :param folder: složka výpočtu
    :param text: co se stalo
    """
    time = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
    author = f"{current_process().name}-{current_thread().name}"
    with open(os.path.join(folder, author + ".log"), "a", encoding="utf-8") as file:
        file.write(f"{time} | {author} | PID {os.getpid()} | {text}\n")
        file.flush()
        os.fsync(file.fileno())


def read_last_log():
    """
    Spojí deníky všech procesů a vláken z posledního výpočtu.
    :return: seznam řádků seřazených podle času
    """
    if not os.path.isdir(LOGS_FOLDER):
        return []
    folder = os.path.join(LOGS_FOLDER, max(os.listdir(LOGS_FOLDER)))
    lines = []
    for name in os.listdir(folder):
        with open(os.path.join(folder, name), "r", encoding="utf-8") as file:
            lines += file.read().splitlines()
    return sorted(lines)
