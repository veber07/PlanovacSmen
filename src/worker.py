import sys
from multiprocessing import Process, parent_process

from log import write_log
from search import find_schedules

SAVED_SCHEDULES = 1000
STEPS_BETWEEN_CHECKS = 1000
STEPS_BETWEEN_LOGS = 200000


class Worker(Process):
    """Výpočetní proces, bere si úlohy z fronty, dokud nedostane None."""

    def __init__(self, number, problem, tasks, messages, found, running, stopped, log_folder):
        """
        Uloží zadání a sdílené objekty.
        :param number: číslo pracovníka
        :param problem: zadání
        :param tasks: fronta úloh od hlavního procesu
        :param messages: fronta zpráv pro hlavní proces, zpráva je (číslo pracovníka, druh, obsah)
        :param found: sdílený počet nalezených rozpisů
        :param running: událost, která je při pauze vypnutá
        :param stopped: událost, která se zapne, když má výpočet skončit
        :param log_folder: složka pro deník
        """
        super().__init__(name=f"pracovnik-{number}", daemon=True)
        self.number = number
        self.problem = problem
        self.tasks = tasks
        self.messages = messages
        self.found = found
        self.running = running
        self.stopped = stopped
        self.log_folder = log_folder
        self.steps = 0
        self.finished_tasks = 0

    def run(self):
        """Zpracuje úlohy a nakonec pošle zprávu, že skončil."""
        write_log(self.log_folder, "proces začal")
        try:
            start = self.tasks.get()
            while start is not None:
                if not self.stopped.is_set():
                    write_log(self.log_folder, f"začíná úlohu: {start}")
                    self.search(start)
                    self.finished_tasks += 1
                start = self.tasks.get()
            self.report("skončil")
            write_log(self.log_folder, f"proces končí, kroků {self.steps}")
            self.messages.put((self.number, "konec", None))
        except KeyboardInterrupt:
            sys.exit(1)

    def search(self, start):
        """
        Projde jednu úlohu.
        :param start: začátek rozpisu
        """
        for schedule in find_schedules(self.problem, start, self.can_continue):
            self.save(schedule)

    def save(self, schedule):
        """
        Započítá rozpis a pošle ho hlavnímu procesu, pokud ještě není limit naplněný.
        :param schedule: hotový rozpis
        """
        with self.found.get_lock():
            if self.found.value == self.problem.limit:
                return
            self.found.value += 1
            number = self.found.value
        if number <= SAVED_SCHEDULES:
            self.messages.put((self.number, "rozpis", schedule))
        if number == self.problem.limit:
            self.stopped.set()

    def can_continue(self):
        """
        Jednou za čas pošle svůj stav, počká při pauze a zjistí, zda nemá skončit.
        :return: False, pokud má hledání skončit
        """
        self.steps += 1
        if self.steps % STEPS_BETWEEN_CHECKS != 0:
            return True
        self.report("počítá")
        if self.steps % STEPS_BETWEEN_LOGS == 0:
            write_log(self.log_folder, f"počítá, kroků {self.steps}")
        if not self.running.is_set():
            self.report("čeká na pokračování")
            write_log(self.log_folder, "pauza")
            while not self.running.wait(1):
                self.exit_without_parent()
            write_log(self.log_folder, "pokračuje")
        self.exit_without_parent()
        return not self.stopped.is_set()

    def exit_without_parent(self):
        """Ukončí pracovníka, když hlavní program už neběží."""
        if not parent_process().is_alive():
            write_log(self.log_folder, "hlavní program zmizel, proces končí")
            sys.exit(1)

    def report(self, activity):
        """
        Pošle hlavnímu procesu, co pracovník dělá.
        :param activity: popis činnosti
        """
        text = f"{activity}, hotových úloh {self.finished_tasks}, kroků {self.steps}"
        self.messages.put((self.number, "stav", text))
