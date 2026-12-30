from multiprocessing import Event, Queue, Value
from queue import Empty
from threading import Lock, Thread
from time import monotonic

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
        self.found = Value("q", 0)
        self.running = Event()
        self.stopped = Event()
        self.state = "běží"
        self.state_lock = Lock()
        self.stop_reason = ""
        self.seconds = 0
        self.running_since = monotonic()
        self.schedules = []
        self.activities = {}
        self.workers = []
        self.listener = Thread(target=self.listen, name="posluchac", daemon=True)

    def start(self):
        """Naplní frontu úloh, spustí procesy a vlákno, které je poslouchá."""
        for task in split_work(self.problem, self.problem.processes * TASKS_PER_WORKER):
            self.tasks.put(task)
        for number in range(1, self.problem.processes + 1):
            self.tasks.put(None)
            self.activities[number] = "začíná"
            self.workers.append(Worker(number, self.problem, self.tasks, self.messages,
                                       self.found, self.running, self.stopped,
                                       self.log_folder))
        write_log(self.log_folder, f"výpočet začal, úlohy se rozdělí mezi {len(self.workers)} procesů")
        self.running.set()
        for worker in self.workers:
            worker.start()
        self.listener.start()

    def pause(self):
        """
        Pozastaví procesy.
        :return: False, pokud výpočet zrovna neběží
        """
        with self.state_lock:
            if self.state != "běží":
                return False
            self.seconds = self.elapsed()
            self.state = "pozastaveno"
            self.running.clear()
        write_log(self.log_folder, "uživatel: pauza")
        return True

    def resume(self):
        """
        Nechá pozastavené procesy pokračovat.
        :return: False, pokud výpočet není pozastavený
        """
        with self.state_lock:
            if self.state != "pozastaveno":
                return False
            self.running_since = monotonic()
            self.state = "běží"
            self.running.set()
        write_log(self.log_folder, "uživatel: resume")
        return True

    def elapsed(self):
        """
        Změří čas výpočtu bez pauz.
        :return: počet sekund
        """
        if self.state == "běží":
            return self.seconds + monotonic() - self.running_since
        return self.seconds

    def stop(self):
        """Ukončí výpočet a počká, až všechny procesy skončí."""
        self.request_stop("zastaveno uživatelem")
        self.listener.join()

    def request_stop(self, reason):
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

    def listen(self):
        """Tělo vlákna: přijímá zprávy, dokud všechny procesy neskončí nebo některý nespadne."""
        working = self.problem.processes
        while working > 0 and self.is_active():
            try:
                number, kind, content = self.messages.get(timeout=0.5)
                if kind == "rozpis":
                    self.schedules.append(content)
                elif kind == "stav":
                    self.activities[number] = content
                else:
                    working -= 1
            except Empty:
                self.check_crash()
            if self.problem.timeout is not None and self.elapsed() >= self.problem.timeout:
                self.request_stop("vypršel časový limit")
        self.finish()

    def check_crash(self):
        """Když některý proces spadl, ukončí i ostatní, protože výsledek by nebyl úplný."""
        for worker in self.workers:
            if worker.exitcode is not None and worker.exitcode != 0:
                with self.state_lock:
                    self.state = f"CHYBA, pracovník {worker.number} spadl, výsledky nejsou úplné"
        if not self.is_active():
            self.tasks.cancel_join_thread()
            for worker in self.workers:
                worker.terminate()

    def finish(self):
        """Počká na konec procesů, určí výsledný stav a oznámí ho."""
        for worker in self.workers:
            worker.join()
        with self.state_lock:
            self.seconds = self.elapsed()
            if self.state == "zastavuje se":
                self.state = f"{self.stop_reason}, výsledky nemusí být úplné"
            elif self.is_active() and self.found.value == self.problem.limit:
                self.state = "dokončeno, limit je naplněný"
            elif self.is_active():
                self.state = "dokončeno, prohledáno bylo všechno"
        write_log(self.log_folder, f"výpočet skončil: {self.state}, rozpisů {self.found.value}")
        self.on_finish()
