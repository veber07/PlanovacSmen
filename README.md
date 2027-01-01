# Plánovač směn

Program pomáhá sestavit rozpis denních a nočních služeb lékařů. Řekneš mu, kdo v nemocnici
pracuje a jaká platí pravidla, a on najde rozpisy, které je dodržují.

Autor: Martin Veber, C4a, SPŠE Ječná. Školní projekt z předmětu PV.

---

## 1. Jak program spustit

1. Nainstaluj Python 3 ze stránky [python.org/downloads](https://www.python.org/downloads/), pokud ho v počítači ještě nemáš. Nic dalšího není potřeba.
2. Otevři složku `bin` a dvakrát klikni na `spustit.bat`.
3. Otevře se okno s návodem. Příkaz vždy napiš a potvrď klávesou Enter.

Mimo Windows program spustí příkaz `python3 src/main.py`.

---

## 2. První rozpis za minutu

Napiš postupně tyhle příkazy:

| Krok | Napiš | Co se stane |
|---|---|---|
| 1 | `nacti vo1` | program ukáže lékaře a pravidla, zkontroluj je |
| 2 | `start` | začne hledat a sám napíše, až skončí |
| 3 | `vysledek 1` | ukáže první rozpis |
| 4 | `konec` | program se ukončí |

Rozpis vypadá takhle:

```
------------------------------------------------------------
Po (den 1, týden 1)
  denní: Adam
  noční: Barbora
------------------------------------------------------------
```

Připravená zadání jsou `vo1`, `vt2`, `vu3`, `o4v` a `r5x`. Poslední z nich schválně nemá řešení.

---

## 3. Všechny příkazy

| Napiš | Co to udělá |
|---|---|
| `nacti vo1` | vybere zadání ze souboru `config/vo1.json` |
| `start` | začne hledat rozpisy |
| `stav` | ukáže, kolik rozpisů už je a kdo co dělá |
| `pauza` | výpočet se zastaví a počká |
| `resume` | výpočet pokračuje po pauze |
| `restart` | znovu načte zadání a začne od začátku |
| `vysledek 1` | ukáže rozpis číslo 1 |
| `proc Adam 1 denní` | vysvětlí, proč Adam nemá první den denní službu |
| `denik` | ukáže, co program naposledy dělal |
| `navod` | ukáže, jak krok za krokem zadat vlastní nemocnici |
| `pomoc` | znovu ukáže přehled příkazů |
| `konec` | ukončí program |

Příkazy můžeš psát i během výpočtu. Na velikosti písmen, háčcích a čárkách v příkazech,
jménech lékařů a službách nezáleží, `proc adam 1 nocni` funguje stejně jako `proc Adam 1 noční`.
V názvu a uvnitř souboru se zadáním piš všechno přesně.

---

## 4. Vlastní nemocnice

Stejný postup ti přímo v programu ukáže příkaz `navod`.

1. Ve složce `config` zkopíruj soubor `vu3.json` a přejmenuj ho, třeba na `moje.json`.
2. Otevři ho v Poznámkovém bloku, změň lékaře a pravidla a ulož ho.
3. V programu napiš `nacti moje` a přečti si, jestli vypsaná pravidla sedí.
4. Napiš `start`.

Když zadání změníš během výpočtu, ulož soubor a napiš `restart`.
Všechna pravidla i s vysvětlením jsou v [dokumentaci](doc/dokumentace.md#7-konfigurace).

---

## 5. Kde najdu výsledky

Ve složce `results`. Po každém výpočtu tam přibude textový soubor s rozpisy.
Ukládá se nejvýš prvních 1000 rozpisů, ostatní se jen spočítají.

---

## 6. Když něco nejde

| Co vidíš | Co s tím |
|---|---|
| okno napíše, že `python` ani `py` nezná | nainstaluj Python podle kapitoly 1 |
| `POZOR: Soubor ... ve složce config není` | zkontroluj název, píše se bez `.json` |
| `POZOR: Chyba zápisu JSON na řádku 12` | na tom řádku nebo těsně nad ním chybí čárka, uvozovka nebo závorka |
| `POZOR: Neznámá hodnota` | v zadání je překlep, povolené hodnoty program vypíše |
| `POZOR: Řešení neexistuje` | pravidla nejdou splnit, uber některé nebo přidej lékaře |
| výpočet trvá moc dlouho | napiš `konec`, nebo v zadání nastav `limit` či `timeout` |

---

## Pro vývojáře

Testy spustí `bin/testy.bat`, nebo `python -m unittest discover -s test -v`.
Podrobný popis programu je v [doc/dokumentace.md](doc/dokumentace.md).
