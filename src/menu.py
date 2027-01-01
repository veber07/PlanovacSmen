"""Autor: Martin Veber, C4a, SPŠE Ječná. Použití AI je popsané v doc/dokumentace.md."""
import os

from computation import Computation
from config import ConfigError, load_problem
from diagnosis import find_contradiction, find_obstacles
from log import create_log_folder, read_last_log
from presentation import LINE, format_schedule, save_schedules

CONFIG_FOLDER = os.path.join(os.path.dirname(__file__), "..", "config")
SHOWN_LOG_LINES = 20
USER_STOP = "zastaveno uživatelem"
PROMPT = "Napiš příkaz: "
ACCENTED = "áčďéěíňóřšťúůýž"
PLAIN = "acdeeinorstuuyz"
HELP = f"""{LINE}
PLÁNOVAČ SMĚN
{LINE}
Jak začít:
  1. nacti vo1       vybere zadání ze souboru config/vo1.json
  2. start           začne hledat rozpisy
  3. vysledek 1      ukáže první nalezený rozpis

Když se počítá:
  stav               kolik rozpisů už je a kdo co dělá
  pauza              výpočet se zastaví a počká
  resume             výpočet pokračuje po pauze
  restart            znovu načte zadání a začne od začátku

Další příkazy:
  proc Adam 1 denní  proč Adam nemá první den denní službu
  denik              co program naposledy dělal
  navod              jak krok za krokem zadat vlastní nemocnici
  pomoc              znovu ukáže tento přehled
  konec              ukončí program"""
GUIDE = f"""{LINE}
NÁVOD: VLASTNÍ NEMOCNICE
{LINE}
1. Ve složce config zkopíruj soubor vu3.json a přejmenuj ho na moje.json.
2. Otevři ho v Poznámkovém bloku a změň:
     days       počet dní
     limit      kolik rozpisů hledat, null znamená všechny
     timeout    nejdelší čas v sekundách, null znamená bez omezení
     doctors    jména lékařů a jejich atestace
     staffing   kolik lékařů má být na denní a na noční
     rules      pravidla, mezi nimi jsou čárky, za posledním není
3. Ulož ho a napiš sem: nacti moje
4. Přečti si vypsaná pravidla. Když sedí, napiš: start
5. Až výpočet skončí, napiš: vysledek 1
Když zadání změníš během výpočtu, ulož ho a napiš: restart
{LINE}
Jak zapsat pravidlo:
Adam nesmí v pondělí
  {{"rule": "forbidden", "doctor": "Adam", "weekdays": ["Po"]}}
Adam smí jen v noci (zakážeme mu denní)
  {{"rule": "forbidden", "doctor": "Adam", "kinds": ["denní"]}}
Eva smí mít nejvýš 3 služby týdně
  {{"rule": "count", "doctor": "Eva", "every_week": true, "maximum": 3}}
Adam a Eva nesmějí sloužit spolu
  {{"rule": "apart", "doctors": ["Adam", "Eva"]}}
Všechna pravidla jsou v souboru doc/dokumentace.md, kapitola 7."""


def simplify(text):
    """
    Převede text na malá písmena bez háčků a čárek, aby šlo psát noční i NOCNI.
    :param text: text od uživatele nebo ze zadání
    :return: zjednodušený text
    """
    text = text.lower()
    for i in range(len(ACCENTED)):
        text = text.replace(ACCENTED[i], PLAIN[i])
    return text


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
            "denik": self.show_log, "navod": self.show_guide,
            "pomoc": self.show_help, "konec": self.close,
        }

    def run(self):
        """Čte příkazy, dokud uživatel program neukončí."""
        self.show_help([])
        try:
            while self.is_open:
                print(LINE)
                self.run_command(input(PROMPT).split())
        except (KeyboardInterrupt, EOFError):
            print()
        finally:
            self.stop_computation()
            print("Program je ukončený.")

    def run_command(self, words):
        """
        Provede jeden příkaz, u neznámého poradí, co dělat.
        :param words: slova, která uživatel napsal
        """
        try:
            if len(words) > 0 and simplify(words[0]) in self.commands:
                self.commands[simplify(words[0])](words[1:])
            else:
                print("Tenhle příkaz neznám. Všechny příkazy ukáže: pomoc")
        except ConfigError as error:
            print(f"POZOR: {error}")

    def show_help(self, arguments):
        """Vypíše přehled příkazů."""
        print(HELP)

    def show_guide(self, arguments):
        """Vypíše návod, jak zadat vlastní nemocnici."""
        print(GUIDE)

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
        print(f"Zadání {arguments[0]} je načtené.")
        print(f"Lékaři: {', '.join(problem.doctors)}")
        print(f"Začátek: {problem.shifts[0].weekday}, počet dní: {problem.shifts[-1].day}")
        print(f"Kolik rozpisů hledám: {problem.limit or 'všechny'}")
        print(f"Nejdelší čas v sekundách: {problem.timeout or 'bez omezení'}")
        print("Pravidla:")
        for rule in problem.rules:
            print(f"- {rule}")
        for doctor in problem.preferences:
            print(f"- přání: {doctor} má raději {problem.preferences[doctor]}")
        print("Sedí to? Napiš start. Pokud už výpočet běží, napiš restart.")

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
        print("Hledám rozpisy. Až skončím, napíšu to sem. Průběh ukáže: stav")
        self.computation.start()

    def stop_computation(self):
        """Ukončí výpočet a počká, až skončí všechny procesy i vlákno."""
        if self.computation is not None:
            self.computation.stop(USER_STOP)
            self.computation.listener.join()

    def announce_end(self, computation):
        """
        Uloží rozpisy a oznámí konec, volá ji vlákno, které poslouchá procesy.
        :param computation: výpočet, který skončil
        """
        path = save_schedules(computation.problem, computation.schedules,
                              os.path.basename(computation.log_folder))
        print(f"\n{LINE}\nVÝPOČET SKONČIL: {computation.state}")
        print(f"Nalezeno rozpisů: {computation.found.value}")
        print(f"Uloženo rozpisů: {len(computation.schedules)}, najdeš je v souboru:\n{path}")
        if len(computation.schedules) > 0:
            print("První rozpis ukáže: vysledek 1")
        if computation.stop_reason != USER_STOP:
            print(f"{LINE}\n{PROMPT}", end="", flush=True)

    def show_status(self, arguments):
        """Vypíše stav výpočtu a činnost každého pracovníka."""
        computation = self.current()
        print(f"Stav: {computation.state}")
        print(f"Čas: {computation.elapsed():.1f} s")
        print(f"Nalezeno rozpisů: {computation.found.value}")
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
        print(f"ROZPIS {(arguments + ['1'])[0]}\n{format_schedule(self.computation.problem, schedule)}")

    def explain(self, arguments):
        """
        Zkusí lékaře dosadit do prvního rozpisu a vypíše pravidla, která tomu brání.
        :param arguments: jméno lékaře, pořadí dne a druh služby
        """
        schedule = self.find_schedule("1")
        problem = self.computation.problem
        names = [simplify(name) for name in problem.doctors]
        shifts = [simplify(f"{shift.day} {shift.kind}") for shift in problem.shifts]
        wanted_shift = simplify(" ".join(arguments[1:]))
        if wanted_shift not in shifts or simplify(arguments[0]) not in names:
            raise ConfigError("Zadej lékaře, den a službu, například: proc Adam 1 denní")
        doctor = list(problem.doctors)[names.index(simplify(arguments[0]))]
        index = shifts.index(wanted_shift)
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
