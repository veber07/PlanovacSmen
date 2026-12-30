import os

from computation import Computation
from config import ConfigError, load_problem
from diagnosis import find_contradiction, find_obstacles
from log import create_log_folder, read_last_log
from presentation import format_schedule, save_schedules

CONFIG_FOLDER = os.path.join(os.path.dirname(__file__), "..", "config")
SHOWN_LOG_LINES = 20
HELP = """Příkazy:
  nacti vo1    vybere zadání config/vo1.json a vypíše jeho pravidla
  start        zahájí výpočet
  stav         ukáže, co dělají pracovníci
  pauza        pozastaví výpočet
  resume       pokračuje v pozastaveném výpočtu
  restart      znovu načte soubor se zadáním a začne od začátku
  vysledek 1   vypíše nalezený rozpis číslo 1
  proc Adam 1 denní   vysvětlí, proč Adam není v prvním rozpisu první den na denní
  denik        vypíše konec deníku z posledního výpočtu
  konec        ukončí výpočet i program"""


class Menu:
    """Ovládání programu z klávesnice."""

    def __init__(self):
        """Připraví příkazy, žádný výpočet nezahájí."""
        self.path = None
        self.computation = None
        self.is_open = True
        self.commands = {
            "nacti": self.load, "start": self.start, "stav": self.show_status,
            "pauza": self.pause, "resume": self.resume, "restart": self.restart,
            "vysledek": self.show_schedule, "proc": self.explain,
            "denik": self.show_log, "konec": self.close,
        }

    def run(self):
        """Čte příkazy, dokud uživatel program neukončí."""
        print(HELP)
        try:
            while self.is_open:
                self.run_command(input("> ").split())
        except (KeyboardInterrupt, EOFError):
            print("Konec")
        finally:
            self.stop_computation()

    def run_command(self, words):
        """
        Provede jeden příkaz, místo neznámého vypíše nápovědu.
        :param words: slova, která uživatel napsal
        """
        try:
            if len(words) > 0 and words[0] in self.commands:
                self.commands[words[0]](words[1:])
            else:
                print(HELP)
        except ConfigError as error:
            print(f"Chyba: {error}")

    def current(self):
        """
        Vrátí poslední výpočet.
        :return: výpočet, pokud ještě žádný nebyl, vyhodí ConfigError
        """
        if self.computation is None:
            raise ConfigError("Nejdřív spusť výpočet příkazem start")
        return self.computation

    def load(self, arguments):
        """
        Vybere zadání a vypíše, jak mu program rozumí.
        :param arguments: seznam s názvem souboru bez přípony
        """
        if len(arguments) != 1:
            raise ConfigError("Napiš název zadání, například: nacti vo1")
        path = os.path.join(CONFIG_FOLDER, arguments[0] + ".json")
        problem = load_problem(path)
        self.path = path
        for rule in problem.rules:
            print(f"- {rule}")
        for doctor in problem.preferences:
            print(f"- přání: {doctor} má raději {problem.preferences[doctor]}")
        print("Zadání je načtené. Výpočet zahájí start, běžící výpočet nahradí restart.")

    def start(self, arguments):
        """Zahájí výpočet, pokud už nějaký neběží."""
        if self.computation is not None and self.computation.is_active():
            raise ConfigError("Výpočet už běží, od začátku ho spustí restart")
        self.restart(arguments)

    def restart(self, arguments):
        """Zkontroluje zadání, ukončí starý výpočet a začne nový."""
        if self.path is None:
            raise ConfigError("Nejdřív vyber zadání, například: nacti vo1")
        problem = load_problem(self.path)
        reason = find_contradiction(problem)
        if reason is not None:
            raise ConfigError(f"Řešení neexistuje. {reason}")
        self.stop_computation()
        self.computation = Computation(problem, create_log_folder(), self.announce_end)
        self.computation.start()
        print("Výpočet začal.")

    def stop_computation(self):
        """Ukončí výpočet a počká, až skončí všechny procesy i vlákno."""
        if self.computation is not None:
            self.computation.stop("zastaveno uživatelem")
            self.computation.listener.join()

    def announce_end(self, computation):
        """
        Uloží rozpisy a oznámí konec, volá ji vlákno, které poslouchá procesy.
        :param computation: výpočet, který skončil
        """
        path = save_schedules(computation.problem, computation.schedules,
                              os.path.basename(computation.log_folder))
        print(f"\nVýpočet skončil: {computation.state}. Rozpisů: {computation.found.value}")
        print(f"Uloženo rozpisů: {len(computation.schedules)}, soubor {path}")

    def show_status(self, arguments):
        """Vypíše stav výpočtu a činnost každého pracovníka."""
        computation = self.current()
        print(f"Stav: {computation.state}, čas {computation.elapsed():.1f} s, "
              f"rozpisů {computation.found.value}")
        for worker in computation.workers:
            print(f"{worker.name} (PID {worker.pid}): {computation.activities[worker.number]}")

    def pause(self, arguments):
        """Pozastaví výpočet."""
        self.current().pause()
        print(f"Stav: {self.computation.state}")

    def resume(self, arguments):
        """Pokračuje v pozastaveném výpočtu."""
        self.current().resume()
        print(f"Stav: {self.computation.state}")

    def find_schedule(self, text):
        """
        Najde uložený rozpis.
        :param text: číslo rozpisu od uživatele
        :return: rozpis, při špatném čísle vyhodí ConfigError
        """
        schedules = self.current().schedules
        if not text.isdecimal() or not 1 <= int(text) <= len(schedules):
            raise ConfigError(f"Takový rozpis není, uložených rozpisů: {len(schedules)}")
        return schedules[int(text) - 1]

    def show_schedule(self, arguments):
        """
        Vypíše jeden nalezený rozpis.
        :param arguments: seznam s číslem rozpisu, bez čísla se vypíše první
        """
        schedule = self.find_schedule((arguments + ["1"])[0])
        print(format_schedule(self.computation.problem, schedule))

    def explain(self, arguments):
        """
        Zkusí lékaře dosadit do prvního rozpisu a vypíše pravidla, která tomu brání.
        :param arguments: jméno lékaře, pořadí dne a druh služby
        """
        schedule = self.find_schedule("1")
        problem = self.computation.problem
        names = [f"{shift.day} {shift.kind}" for shift in problem.shifts]
        if " ".join(arguments[1:]) not in names or arguments[0] not in problem.doctors:
            raise ConfigError("Zadej lékaře, den a službu, například: proc Adam 1 denní")
        doctor = arguments[0]
        index = names.index(" ".join(arguments[1:]))
        if doctor in schedule[index]:
            print(f"{doctor} na této službě je.")
            return
        for colleague in schedule[index]:
            team = [doctor if member == colleague else member for member in schedule[index]]
            obstacles = find_obstacles(problem, schedule, index, team)
            print(f"{doctor} místo {colleague}: {'nejde' if len(obstacles) > 0 else 'šlo by to'}")
            for rule in obstacles:
                print(f"   {rule}")

    def show_log(self, arguments):
        """Vypíše poslední události, funguje i po pádu a novém spuštění programu."""
        print("".join(read_last_log()[-SHOWN_LOG_LINES:]))

    def close(self, arguments):
        """Ukončí hlavní smyčku, výpočet zastaví metoda run."""
        self.is_open = False
