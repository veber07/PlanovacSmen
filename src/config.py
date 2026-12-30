import json

from rules import (AfterNightRule, ApartRule, CompanionRule, ForbiddenRule,
                   OneShiftPerDayRule, QualificationRule, WeeklyCountRule)
from shift import KINDS, WEEKDAYS, create_shifts

RULE_CLASSES = {
    "forbidden": ForbiddenRule,
    "one_shift_per_day": OneShiftPerDayRule,
    "after_night": AfterNightRule,
    "weekly_count": WeeklyCountRule,
    "apart": ApartRule,
    "companion": CompanionRule,
    "qualification": QualificationRule,
}


class ConfigError(Exception):
    """Zadání v souboru je napsané špatně."""


class Problem:
    """Celé zadání jedné nemocnice."""

    def __init__(self, doctors, shifts, rules, limit, timeout, processes):
        """
        Uloží zadání.
        :param doctors: slovník, jméno lékaře a seznam jeho atestací
        :param shifts: seznam všech služeb
        :param rules: seznam pravidel
        :param limit: kolik rozpisů hledat, None znamená všechny
        :param timeout: kolik sekund nejvýš hledat, None znamená bez omezení
        :param processes: počet výpočetních procesů
        """
        self.doctors = doctors
        self.shifts = shifts
        self.rules = rules
        self.limit = limit
        self.timeout = timeout
        self.processes = processes


def check_known(values, known_values):
    """
    Odhalí překlep, třeba jméno lékaře, který v nemocnici není.
    :param values: seznam hodnot ze zadání
    :param known_values: všechny povolené hodnoty
    :return: nic, při neznámé hodnotě vyhodí ConfigError
    """
    for value in values:
        if value not in known_values:
            raise ConfigError(f"Neznámá hodnota: {value}. Povolené jsou: {', '.join(known_values)}")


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
        for weekday in weekdays:
            staffing[item["kind"]][weekday] = item["size"]
    for kind in KINDS:
        for weekday in WEEKDAYS:
            if weekday not in staffing[kind]:
                raise ConfigError(f"Chybí počet lékařů: {weekday} {kind}")
    return staffing


def create_rule(item, doctors):
    """
    Tovární metoda, vytvoří pravidlo podle jeho názvu v souboru.
    :param item: slovník s názvem pravidla (rule) a jeho parametry
    :param doctors: slovník lékařů a jejich atestací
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
        shifts = create_shifts(data["days"], create_staffing(data["staffing"]))
        rules = [create_rule(item, doctors) for item in data["rules"]]
        if data["processes"] < 1:
            raise ConfigError("Počet procesů musí být aspoň 1")
        for name in ("limit", "timeout"):
            if data[name] is not None and data[name] < 1:
                raise ConfigError(f"Položka {name} musí být aspoň 1, nebo null")
        return Problem(doctors, shifts, rules, data["limit"], data["timeout"], data["processes"])
    except FileNotFoundError:
        raise ConfigError(f"Soubor {path} neexistuje")
    except json.JSONDecodeError as error:
        raise ConfigError(f"Chyba zápisu JSON na řádku {error.lineno}")
    except KeyError as error:
        raise ConfigError(f"V zadání chybí položka {error}")
    except TypeError as error:
        raise ConfigError(f"Špatný parametr v zadání: {error}")
