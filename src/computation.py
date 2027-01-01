"""Autor: Martin Veber, C4a, SPŠE Ječná. Použití AI je popsané v doc/dokumentace.md."""
import threading
from multiprocessing import Event, Lock, Queue, Value
from queue import Empty
from time import time

from log import write_log
from search import split_work
from worker import Worker

TASKS_PER_WORKER = 10


class Computation:
    """Jeden výpočet: rozdá práci procesům, řídí je a sbírá výsledky."""

    def __init__(self, problem, log_folder, on_finish):
        """
        Připraví fronty, události a sdílené počítadlo.
        :param problem: zadání
        :param log_folder: složka pro deník
        :param on_finish: funkce, která se zavolá, až výpočet skončí
        """
        self.problem = problem
        self.log_folder = log_folder
        self.on_finish = on_finish
        self.tasks = Queue()
        self.messages = Queue()
        self.found = Value("q", 0, lock=False)
        self.found_lock = Lock()
        self.running = Event()
        self.stopped = Event()
        self.state = "běží"
        self.state_lock = threading.Lock()
        self.stop_reason = None
        self.seconds = 0
        self.running_since = time()
        self.schedules = []
        self.activities = {}
        self.workers = []
        self.listener = threading.Thread(target=self.listen, name="posluchac")

    def start(self):
        """Naplní frontu úloh, spustí procesy a vlákno, které je poslouchá."""
        write_log(self.log_folder, f"výpočet začal, procesů {self.problem.processes}")
        for task in split_work(self.problem, self.problem.processes * TASKS_PER_WORKER):
            self.tasks.put(task)
        self.running.set()
        for number in range(1, self.problem.processes + 1):
            self.tasks.put(None)
            self.activities[number] = "začíná"
            worker = Worker(number, self)
            self.workers.append(worker)
            worker.start()
        self.listener.start()

    def pause(self):
        """Pozastaví procesy, pokud výpočet běží."""
        with self.state_lock:
            if self.state == "běží":
                self.seconds = self.elapsed()
                self.state = "pozastaveno"
                self.running.clear()
        write_log(self.log_folder, "uživatel: pauza")

    def resume(self):
        """Nechá pozastavené procesy pokračovat."""
        with self.state_lock:
            if self.state == "pozastaveno":
                self.running_since = time()
                self.state = "běží"
                self.running.set()
        write_log(self.log_folder, "uživatel: resume")

    def stop(self, reason):
        """
        Dá procesům pokyn, aby skončily, a na nic nečeká.
        :param reason: důvod, který uvidí uživatel
        """
        with self.state_lock:
            if self.state in ("běží", "pozastaveno"):
                self.seconds = self.elapsed()
                self.state = "zastavuje se"
                self.stop_reason = reason
                self.stopped.set()
                self.running.set()

    def is_active(self):
        """
        Zjistí, zda výpočet ještě neskončil.
        :return: True, pokud běží, je pozastavený nebo se zastavuje
        """
        return self.state in ("běží", "pozastaveno", "zastavuje se")

    def elapsed(self):
        """
        Změří čas výpočtu bez pauz.
        :return: počet sekund
        """
        if self.state == "běží":
            return self.seconds + time() - self.running_since
        return self.seconds

    def listen(self):
        """Tělo vlákna: přijímá zprávy, hlídá čas a pád procesů a nakonec oznámí výsledek."""
        working = list(self.workers)
        while len(working) > 0:
            try:
                number, kind, content = self.messages.get(timeout=0.5)
                if kind == "rozpis":
                    self.schedules.append(content)
                elif kind == "stav":
                    self.activities[number] = content
                else:
                    working = [worker for worker in working if worker.number != number]
            except Empty:
                alive = [worker for worker in working if worker.is_alive()]
                if len(alive) < len(working) and self.messages.empty():
                    self.stop("CHYBA, některý pracovník spadl")
                    for worker in alive:
                        worker.terminate()
                    working = []
            if self.problem.timeout is not None and self.elapsed() >= self.problem.timeout:
                self.stop("vypršel časový limit")
        for worker in self.workers:
            worker.join()
        while not self.tasks.empty():
            self.tasks.get()
        with self.state_lock:
            self.seconds = self.elapsed()
            if self.stop_reason is not None:
                self.state = f"{self.stop_reason}, výsledky nemusí být úplné"
            elif self.found.value == self.problem.limit:
                self.state = "dokončeno, limit je naplněný"
            else:
                self.state = "dokončeno, prohledáno bylo všechno"
        write_log(self.log_folder, f"výpočet skončil: {self.state}, rozpisů {self.found.value}")
        self.on_finish(self)
