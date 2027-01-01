"""Autor: Martin Veber, C4a, SPŠE Ječná. Použití AI je popsané v doc/dokumentace.md."""
from multiprocessing import Process
from time import sleep

from log import write_log
from search import find_schedules

SAVED_SCHEDULES = 1000
STEPS_BETWEEN_CHECKS = 1000


class Worker(Process):
    """Výpočetní proces, bere si úlohy z fronty, dokud nedostane None."""

    def __init__(self, number, computation):
        """
        Vezme si z výpočtu zadání a sdílené objekty.
        :param number: číslo pracovníka
        :param computation: výpočet, ke kterému pracovník patří
        """
        super().__init__(name=f"pracovnik-{number}")
        self.number = number
        self.problem = computation.problem
        self.log_folder = computation.log_folder
        self.tasks = computation.tasks
        self.messages = computation.messages
        self.found = computation.found
        self.found_lock = computation.found_lock
        self.running = computation.running
        self.stopped = computation.stopped
        self.steps = 0
        self.finished_tasks = 0

    def run(self):
        """Zpracuje úlohy a nakonec pošle zprávu, že skončil."""
        start = self.tasks.get()
        while start is not None:
            if not self.stopped.is_set():
                write_log(self.log_folder, f"začíná úlohu: {start}")
                for schedule in find_schedules(self.problem, start, self.can_continue):
                    self.save(schedule)
                self.finished_tasks += 1
            start = self.tasks.get()
        write_log(self.log_folder, f"proces končí, kroků {self.steps}")
        self.report("skončil")
        self.messages.put((self.number, "konec", None))

    def save(self, schedule):
        """
        Započítá rozpis a pošle ho hlavnímu procesu, pokud ještě není limit naplněný.
        :param schedule: hotový rozpis
        """
        with self.found_lock:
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
        if not self.running.is_set():
            self.report("čeká na pokračování")
            write_log(self.log_folder, "pauza")
            while not self.running.is_set():
                sleep(0.1)
            write_log(self.log_folder, "pokračuje")
        return not self.stopped.is_set()

    def report(self, activity):
        """
        Pošle hlavnímu procesu, co pracovník dělá.
        :param activity: popis činnosti
        """
        text = f"{activity}, hotových úloh {self.finished_tasks}, kroků {self.steps}"
        self.messages.put((self.number, "stav", text))
