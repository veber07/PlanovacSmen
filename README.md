# Plánovač směn

Školní projekt z předmětu PV. Program hledá přípustné rozpisy denních a nočních služeb lékařů
a počítá na více jádrech procesoru zároveň.

Autor: Martin Veber, C4a, SPŠE Ječná. Kompletní dokumentace je v [doc/dokumentace.md](doc/dokumentace.md).

## Spuštění

Je potřeba jen Python 3, žádné další knihovny se neinstalují.

- Windows: dvojklik na `bin/spustit.bat`
- příkazová řádka: `python src/main.py`
- testy: dvojklik na `bin/testy.bat`, nebo `python -m unittest discover -s test -v`

Po spuštění se nic nepočítá, program čeká na příkaz.

## Příkazy

| Příkaz | Co udělá |
|---|---|
| `nacti vo1` | vybere zadání `config/vo1.json`, zkontroluje ho a vypíše jeho pravidla česky |
| `start` | zahájí výpočet |
| `stav` | ukáže stav výpočtu a činnost každého procesu |
| `pauza`, `resume` | pozastaví výpočet a pokračuje v něm |
| `restart` | znovu načte soubor a začne od začátku |
| `vysledek 1` | vypíše rozpis číslo 1 |
| `proc Adam 1 denní` | vysvětlí, proč Adam není v prvním rozpisu první den na denní |
| `denik` | vypíše konec deníku z posledního výpočtu |
| `konec` | ukončí výpočet i program |

## Nové zadání

1. Zkopíruj ve složce `config` nejpodobnější soubor, například `vu3.json`, a přejmenuj ho.
2. Uprav ho v Poznámkovém bloku. Význam všech položek je v [dokumentaci](doc/dokumentace.md#7-konfigurace).
3. Napiš `nacti nazev` bez přípony a zkontroluj, že program vypsaným pravidlům rozumí správně.
4. Napiš `start`. Když se zadání během výpočtu změní, ulož soubor a napiš `restart`.

Výsledky jsou ve složce `results`, deník ve složce `logs`.
