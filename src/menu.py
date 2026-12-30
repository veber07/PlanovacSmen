import os

from computation import Computation
from config import ConfigError, load_problem
from diagnosis import find_impossible_day, find_obstacles
from log import create_log_folder, read_last_log
from presentation import format_schedule, save_schedules

CONFIG_FOLDER = os.path.join(os.path.dirname(__file__), "..", "config")
HELP = """Příkazy:
  nacti vo1    vybere zadání config/vo1.json
  start        zahájí výpočet
  stav         ukáže, co dělají pracovníci
  pauza        pozastaví výpočet
  resume       pokračuje v pozastaveném výpočtu
  restart      znovu načte soubor se zadáním a začne od začátku
  vysledek 1   vypíše nalezený rozpis číslo 1
  zadani       vypíše načtená pravidla česky
  proc Adam 1 denní     proč Adam nemůže první den na denní
  proc Adam 1 denní 3   proč tam není v rozpisu číslo 3
  denik        vypíše konec deníku z posledního výpočtu
  konec        ukončí výpočet i program"""
SHOWN_LOG_LINES = 20


class Menu:
    """Ovládání programu z klávesnice."""

    def __init__(self):
        """Připraví příkazy, žádný výpočet nezahájí."""
        self.name = None
        self.computation = None
        self.is_open = True
        self.commands = {
            "nacti": self.load,
            "start": self.start,
            "stav": self.show_status,
            "pauza": self.pause,
            "resume": self.resume,
            "restart": self.restart,
            "vysledek": self.show_schedule,
            "zadani": self.show_rules,
            "proc": self.explain,
            "denik": self.show_log,
            "konec": self.close,
        }

    def run(self):
        """Čte příkazy, dokud uživatel program neukončí."""
        print(HELP)
        while self.is_open:
            try:
                words = input("> ").split()
                if len(words) > 0 and words[0] in self.commands:
                    self.commands[words[0]](words[1:])
                elif len(words) > 0:
                    print(HELP)
            except ConfigError as error:
                print(f"Chyba: {error}")
            except (KeyboardInterrupt, EOFError):
                self.close([])

    def read_problem(self, name):
        """
        Načte zadání ze složky config.
        :param name: název souboru bez přípony
        :return: objekt Problem
        """
        if name is None:
            raise ConfigError("Nejdřív vyber zadání, například: nacti vo1")
        return load_problem(os.path.join(CONFIG_FOLDER, name + ".json"))

    def is_computing(self):
        """
        Zjistí, zda je nějaký výpočet rozdělaný.
        :return: True, pokud běží nebo je pozastavený
        """
        return self.computation is not None and self.computation.is_active()

    def load(self, arguments):
        """
        Vybere a zkontroluje zadání.
        :param arguments: seznam s názvem souboru
        """
        if len(arguments) != 1:
            raise ConfigError("Napiš název zadání, například: nacti vo1")
        self.read_problem(arguments[0])
        self.name = arguments[0]
        print("Zadání je v pořádku. Výpočet zahájí příkaz start nebo restart.")

    def start(self, arguments):
        """Zahájí výpočet."""
        if self.is_computing():
            print("Výpočet už běží. Znovu od začátku ho spustí restart.")
        else:
            self.begin(self.read_problem(self.name))

    def restart(self, arguments):
        """Nejdřív zkontroluje nové zadání, potom ukončí starý výpočet a začne znovu."""
        problem = self.read_problem(self.name)
        if self.computation is not None:
            self.computation.stop()
        self.begin(problem)

    def begin(self, problem):
        """
        Vytvoří nový výpočet a spustí ho, pokud jde každý den aspoň samostatně obsadit.
        :param problem: zadání
        """
        shift = find_impossible_day(problem)
        if shift is not None:
            self.computation = None
            print(f"Řešení neexistuje. Služby nejde obsadit: {shift.weekday}, {shift.week}. týden.")
            return
        self.computation = Computation(problem, create_log_folder(), self.announce_end)
        self.computation.start()
        print("Výpočet začal.")

    def announce_end(self):
        """Uloží rozpisy a oznámí konec výpočtu, volá ji vlákno, které poslouchá procesy."""
        computation = self.computation
        print(f"\nVýpočet skončil: {computation.state}. Rozpisů: {computation.found.value}")
        if len(computation.schedules) > 0:
            name = os.path.basename(computation.log_folder)
            path = save_schedules(computation.problem, computation.schedules, name)
            print(f"Uloženo rozpisů: {len(computation.schedules)}, soubor {path}")

    def show_status(self, arguments):
        """Vypíše stav výpočtu a činnost každého pracovníka."""
        if self.computation is None:
            print("Zatím nebyl spuštěn žádný výpočet.")
            return
        print(f"Stav: {self.computation.state}")
        print(f"Čas bez pauz: {self.computation.elapsed():.1f} s")
        print(f"Nalezeno rozpisů: {self.computation.found.value}")
        for worker in self.computation.workers:
            print(f"Pracovník {worker.number} (PID {worker.pid}): "
                  f"{self.computation.activities[worker.number]}")

    def pause(self, arguments):
        """Pozastaví výpočet."""
        if self.computation is not None and self.computation.pause():
            print("Výpočet je pozastavený.")
        else:
            print("Žádný výpočet neběží.")

    def resume(self, arguments):
        """Pokračuje v pozastaveném výpočtu."""
        if self.computation is not None and self.computation.resume():
            print("Výpočet pokračuje.")
        else:
            print("Žádný výpočet není pozastavený.")

    def find_schedule(self, text):
        """
        Najde uložený rozpis.
        :param text: číslo rozpisu od uživatele
        :return: rozpis, při špatném čísle vyhodí ConfigError
        """
        schedules = [] if self.computation is None else self.computation.schedules
        if not text.isdecimal() or not 1 <= int(text) <= len(schedules):
            raise ConfigError(f"Takový rozpis není. Uložených rozpisů: {len(schedules)}")
        return schedules[int(text) - 1]

    def show_schedule(self, arguments):
        """
        Vypíše jeden nalezený rozpis.
        :param arguments: seznam s číslem rozpisu, bez čísla se vypíše první
        """
        schedule = self.find_schedule("1" if len(arguments) == 0 else arguments[0])
        print(format_schedule(self.computation.problem, schedule))

    def show_rules(self, arguments):
        """Vypíše pravidla tak, jak jim program rozumí."""
        problem = self.read_problem(self.name)
        print(f"Dní: {problem.shifts[-1].day + 1}, limit: {problem.limit}, čas: {problem.timeout}, "
              f"procesů: {problem.processes}")
        for rule in problem.rules:
            print(f"- {rule}")
        for doctor in problem.preferences:
            print(f"- přání: {doctor} má raději {problem.preferences[doctor]}")

    def explain(self, arguments):
        """
        Odpoví na otázku, proč lékař nemůže být na zadané službě.
        :param arguments: jméno lékaře, pořadí dne, druh služby a případně číslo rozpisu
        """
        if len(arguments) not in (3, 4):
            raise ConfigError("Napiš například: proc Adam 1 denní")
        doctor, day, kind = arguments[:3]
        if len(arguments) == 3:
            problem = self.read_problem(self.name)
            index = problem.find_shift(doctor, day, kind)
            empty_schedule = [[] for shift in problem.shifts]
            obstacles = find_obstacles(problem, empty_schedule, index, [doctor])
            self.print_obstacles(f"{doctor}, {problem.shifts[index]}", obstacles)
        else:
            schedule = self.find_schedule(arguments[3])
            problem = self.computation.problem
            index = problem.find_shift(doctor, day, kind)
            if doctor in schedule[index]:
                print(f"{doctor} na této službě už je.")
                return
            for colleague in schedule[index]:
                team = [doctor if member == colleague else member for member in schedule[index]]
                obstacles = find_obstacles(problem, schedule, index, team)
                self.print_obstacles(f"{doctor} místo {colleague}, {problem.shifts[index]}", obstacles)

    def print_obstacles(self, change, obstacles):
        """
        Vypíše pravidla, která brání změně.
        :param change: popis změny
        :param obstacles: seznam porušených pravidel
        """
        print(f"{change}: " + ("žádné pravidlo tomu nebrání." if len(obstacles) == 0 else "nejde."))
        for rule in obstacles:
            print(f"   {rule}")

    def show_log(self, arguments):
        """Vypíše poslední události, funguje i po pádu a novém spuštění programu."""
        for line in read_last_log()[-SHOWN_LOG_LINES:]:
            print(line)

    def close(self, arguments):
        """Ukončí výpočet i program."""
        if self.computation is not None:
            self.computation.stop()
        self.is_open = False
