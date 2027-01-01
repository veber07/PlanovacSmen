"""Autor: Martin Veber, C4a, SPŠE Ječná. Použití AI je popsané v doc/dokumentace.md."""
import json
import os

from rules import (AfterNightRule, ApartRule, CompanionRule, ConsecutiveDaysRule, CountRule,
                   ForbiddenRule, OneShiftPerDayRule, QualificationRule)
from shift import KINDS, WEEKDAYS, Shift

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
    """Uživatel zadal něco špatně, zpráva mu řekne co."""


class Problem:
    """Celé zadání jedné nemocnice."""

    def __init__(self, data):
        """
        Zkontroluje zadání a připraví služby a pravidla.
        :param data: slovník ze souboru
        """
        for name in ("days", "processes", "limit", "timeout"):
            if data[name] is not None or name in ("days", "processes"):
                check_number(data[name], 1)
        self.doctors = data["doctors"]
        self.limit = data["limit"]
        self.timeout = data["timeout"]
        self.processes = data["processes"]
        self.preferences = data.get("preferences", {})
        check_known(self.preferences.keys(), self.doctors)
        check_known(self.preferences.values(), KINDS)
        first_weekday = data.get("first_weekday", "Po")
        check_known([first_weekday], WEEKDAYS)
        self.shifts = []
        for day in range(1, data["days"] + 1):
            for kind in KINDS:
                shift = Shift(day, kind, first_weekday)
                shift.size = find_size(shift, data["staffing"])
                self.shifts.append(shift)
        self.rules = [create_rule(item, self) for item in data["rules"]]


def check_number(value, lowest):
    """
    Ověří celé číslo.
    :param value: hodnota ze zadání
    :param lowest: nejmenší povolená hodnota
    """
    if not isinstance(value, int) or value < lowest:
        raise ConfigError(f"Čekám celé číslo aspoň {lowest}, v zadání je: {value}")


def check_known(values, known_values):
    """
    Odhalí překlep, třeba jméno lékaře, který v nemocnici není.
    :param values: hodnoty ze zadání
    :param known_values: všechny povolené hodnoty
    """
    for value in values:
        if value not in known_values:
            allowed = ", ".join([str(known) for known in known_values])
            raise ConfigError(f"Neznámá hodnota: {value}. Povolené jsou: {allowed}")


def find_size(shift, staffing):
    """
    Zjistí, kolik lékařů má na službě být.
    :param shift: služba
    :param staffing: seznam ze souboru, pozdější položka má přednost
    :return: počet lékařů
    """
    size = None
    for item in staffing:
        weekdays = item.get("weekdays", WEEKDAYS)
        check_known(weekdays, WEEKDAYS)
        check_known([item["kind"]], KINDS)
        check_number(item["size"], 0)
        if shift.kind == item["kind"] and shift.weekday in weekdays:
            size = item["size"]
    if size is None:
        raise ConfigError(f"Chybí počet lékařů pro službu {shift}")
    return size


def create_rule(item, problem):
    """
    Tovární metoda, vytvoří pravidlo podle jeho názvu v souboru.
    :param item: slovník s názvem pravidla (rule) a jeho parametry
    :param problem: zadání, které už má lékaře a služby
    :return: objekt pravidla
    """
    parameters = dict(item)
    name = parameters.pop("rule")
    check_known([name], RULE_CLASSES)
    if "doctor" in parameters:
        check_known([parameters["doctor"]], problem.doctors)
    check_known(parameters.get("doctors", []), problem.doctors)
    check_known(parameters.get("companions", []), problem.doctors)
    check_known(parameters.get("weekdays", []), WEEKDAYS)
    check_known(parameters.get("kinds", []), KINDS)
    check_known(parameters.get("weeks", []), range(1, problem.shifts[-1].week + 1))
    check_number(parameters.get("minimum", 0), 0)
    check_number(parameters.get("maximum", 0), 0)
    if name == "qualification":
        qualification = parameters.pop("qualification")
        parameters["qualified_doctors"] = [
            doctor for doctor in problem.doctors if qualification in problem.doctors[doctor]]
    return RULE_CLASSES[name](**parameters)


def load_problem(path):
    """
    Načte zadání ze souboru JSON.
    :param path: cesta k souboru
    :return: objekt Problem, při chybě vyhodí ConfigError
    """
    try:
        with open(path, "r", encoding="utf-8-sig") as file:
            return Problem(json.load(file))
    except FileNotFoundError:
        raise ConfigError(f"Soubor {os.path.basename(path)} ve složce config není")
    except json.JSONDecodeError as error:
        raise ConfigError(f"Chyba zápisu JSON na řádku {error.lineno}")
    except UnicodeDecodeError:
        raise ConfigError("Soubor není v kódování UTF-8, v Poznámkovém bloku dej Uložit jako a vyber UTF-8")
    except KeyError as error:
        raise ConfigError(f"V zadání chybí položka {error}")
    except (TypeError, AttributeError) as error:
        raise ConfigError(f"Špatný parametr v zadání: {error}")
