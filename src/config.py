import json

from rules import (AfterNightRule, ApartRule, CompanionRule, ConsecutiveDaysRule, CountRule,
                   ForbiddenRule, OneShiftPerDayRule, QualificationRule)
from shift import KINDS, WEEKDAYS, create_shifts

RULE_CLASSES = {
    "forbidden": ForbiddenRule,
    "one_shift_per_day": OneShiftPerDayRule,
    "after_night": AfterNightRule,
    "count": CountRule,
    "consecutive_days": ConsecutiveDaysRule,
    "apart": ApartRule,
    "companion": CompanionRule,
    "qualification": QualificationRule,
}


class ConfigError(Exception):
    """Zadání v souboru je napsané špatně."""


class Problem:
    """Celé zadání jedné nemocnice."""

    def __init__(self, doctors, shifts, rules, limit, timeout, processes, preferences):
        """
        Uloží zadání.
        :param doctors: slovník, jméno lékaře a seznam jeho atestací
        :param shifts: seznam všech služeb
        :param rules: seznam pravidel
        :param limit: kolik rozpisů hledat, None znamená všechny
        :param timeout: kolik sekund nejvýš hledat, None znamená bez omezení
        :param processes: počet výpočetních procesů
        :param preferences: nezávazná přání, jméno lékaře a oblíbený druh služby
        """
        self.doctors = doctors
        self.shifts = shifts
        self.rules = rules
        self.limit = limit
        self.timeout = timeout
        self.processes = processes
        self.preferences = preferences

    def find_shift(self, doctor, day, kind):
        """
        Najde službu a zároveň ověří jméno lékaře.
        :param doctor: jméno lékaře
        :param day: pořadí dne jako text, první den je "1"
        :param kind: "denní" nebo "noční"
        :return: pořadí služby v seznamu, při chybě vyhodí ConfigError
        """
        check_known([doctor], self.doctors)
        for i in range(len(self.shifts)):
            if str(self.shifts[i].day + 1) == day and self.shifts[i].kind == kind:
                return i
        raise ConfigError(f"Služba neexistuje: den {day}, {kind}")


def check_known(values, known_values):
    """
    Odhalí překlep, třeba jméno lékaře, který v nemocnici není.
    :param values: seznam hodnot ze zadání
    :param known_values: všechny povolené hodnoty
    :return: nic, při neznámé hodnotě vyhodí ConfigError
    """
    for value in values:
        if value not in known_values:
            raise ConfigError(f"Neznámá hodnota: {value}. Povolené jsou: {', '.join(map(str, known_values))}")


def create_staffing(items):
    """
    Zjistí, kolik lékařů má být na každém druhu služby v každý den v týdnu.
    :param items: seznam ze souboru, pozdější položka má přednost
    :return: slovník staffing[druh služby][den v týdnu]
    """
    staffing = {}
    for kind in KINDS:
        staffing[kind] = {}
    for item in items:
        weekdays = item.get("weekdays", WEEKDAYS)
        check_known(weekdays, WEEKDAYS)
        check_known([item["kind"]], KINDS)
        if item["size"] < 0:
            raise ConfigError("Počet lékařů na službě nesmí být záporný")
        for weekday in weekdays:
            staffing[item["kind"]][weekday] = item["size"]
    for kind in KINDS:
        for weekday in WEEKDAYS:
            if weekday not in staffing[kind]:
                raise ConfigError(f"Chybí počet lékařů: {weekday} {kind}")
    return staffing


def create_rule(item, doctors, shifts):
    """
    Tovární metoda, vytvoří pravidlo podle jeho názvu v souboru.
    :param item: slovník s názvem pravidla (rule) a jeho parametry
    :param doctors: slovník lékařů a jejich atestací
    :param shifts: seznam všech služeb
    :return: objekt pravidla
    """
    parameters = dict(item)
    name = parameters.pop("rule")
    check_known([name], RULE_CLASSES)
    for key in ("doctor", "first_doctor", "second_doctor"):
        if key in parameters:
            check_known([parameters[key]], doctors)
    for key in ("doctors", "companions"):
        check_known(parameters.get(key, []), doctors)
    check_known(parameters.get("weekdays", []), WEEKDAYS)
    check_known(parameters.get("kinds", []), KINDS)
    check_known(parameters.get("weeks", []), range(1, shifts[-1].week + 1))
    for key in ("minimum", "maximum"):
        if parameters.get(key, 0) < 0:
            raise ConfigError(f"Položka {key} nesmí být záporná")
    if name == "qualification":
        qualification = parameters.pop("qualification")
        parameters["qualified_doctors"] = [
            doctor for doctor in doctors if qualification in doctors[doctor]]
    return RULE_CLASSES[name](**parameters)


def load_problem(path):
    """
    Načte zadání ze souboru JSON.
    :param path: cesta k souboru
    :return: objekt Problem, při chybě vyhodí ConfigError
    """
    try:
        with open(path, "r", encoding="utf-8-sig") as file:
            data = json.load(file)
        doctors = data["doctors"]
        if data["processes"] < 1 or data["days"] < 1:
            raise ConfigError("Počet dní i procesů musí být aspoň 1")
        shifts = create_shifts(data["days"], create_staffing(data["staffing"]))
        rules = [create_rule(item, doctors, shifts) for item in data["rules"]]
        preferences = data.get("preferences", {})
        check_known(preferences.keys(), doctors)
        check_known(preferences.values(), KINDS)
        for name in ("limit", "timeout"):
            if data[name] is not None and data[name] < 1:
                raise ConfigError(f"Položka {name} musí být aspoň 1, nebo null")
        return Problem(doctors, shifts, rules, data["limit"], data["timeout"],
                       data["processes"], preferences)
    except FileNotFoundError:
        raise ConfigError(f"Soubor {path} neexistuje")
    except json.JSONDecodeError as error:
        raise ConfigError(f"Chyba zápisu JSON na řádku {error.lineno}")
    except KeyError as error:
        raise ConfigError(f"V zadání chybí položka {error}")
    except TypeError as error:
        raise ConfigError(f"Špatný parametr v zadání: {error}")
