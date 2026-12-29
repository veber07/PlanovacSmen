from multiprocessing import Queue, Value

from search import split_work
from worker import Worker

TASKS_PER_WORKER = 10


class Computation:
    """Jeden výpočet: rozdá práci procesům a posbírá výsledky."""

    def __init__(self, problem):
        """
        Připraví fronty a sdílené počítadlo.
        :param problem: zadání
        """
        self.problem = problem
        self.tasks = Queue()
        self.results = Queue()
        self.found = Value("q", 0)
        self.schedules = []
        self.workers = []

    def start(self):
        """Naplní frontu úloh a spustí procesy."""
        for task in split_work(self.problem, self.problem.processes * TASKS_PER_WORKER):
            self.tasks.put(task)
        for i in range(self.problem.processes):
            self.tasks.put(None)
            self.workers.append(Worker(self.problem, self.tasks, self.results, self.found))
        for worker in self.workers:
            worker.start()

    def wait(self):
        """Odebírá rozpisy, dokud neskončí všechny procesy."""
        working = len(self.workers)
        while working > 0:
            schedule = self.results.get()
            if schedule is None:
                working -= 1
            else:
                self.schedules.append(schedule)
        for worker in self.workers:
            worker.join()
