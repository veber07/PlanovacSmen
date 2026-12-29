from multiprocessing import Process

from search import find_schedules

SAVED_SCHEDULES = 1000


class Worker(Process):
    """Výpočetní proces, bere si úlohy z fronty, dokud nedostane None."""

    def __init__(self, problem, tasks, results, found):
        """
        Uloží zadání a sdílené objekty.
        :param problem: zadání
        :param tasks: fronta úloh od hlavního procesu
        :param results: fronta rozpisů pro hlavní proces
        :param found: sdílený počet nalezených rozpisů
        """
        super().__init__()
        self.problem = problem
        self.tasks = tasks
        self.results = results
        self.found = found

    def run(self):
        """Zpracuje úlohy a nakonec pošle None, že skončil."""
        start = self.tasks.get()
        while start is not None:
            self.search(start)
            start = self.tasks.get()
        self.results.put(None)

    def search(self, start):
        """
        Projde jednu úlohu, po dosažení limitu už nic nehledá.
        :param start: začátek rozpisu
        """
        if self.found.value == self.problem.limit:
            return
        for schedule in find_schedules(self.problem, start):
            if not self.save(schedule):
                return

    def save(self, schedule):
        """
        Započítá rozpis a pošle ho hlavnímu procesu.
        :param schedule: hotový rozpis
        :return: False, pokud už je limit naplněný
        """
        with self.found.get_lock():
            if self.found.value == self.problem.limit:
                return False
            self.found.value += 1
            number = self.found.value
        if number <= SAVED_SCHEDULES:
            self.results.put(schedule)
        return True
