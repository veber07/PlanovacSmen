# Plánovač směn v malé nemocnici: dokumentace

## 1. Identifikace

| | |
|---|---|
| Projekt | Plánovač směn |
| Autor | Martin Veber, třída C4a |
| Kontakt | martinveber07@gmail.com |
| Škola | SPŠE Ječná |
| Datum | 1. 1. 2027 |

Jde o školní projekt z předmětu PV. Při vývoji byl použit AI nástroj Claude, u commitů je uveden jako spoluautor.

## 2. Specifikace požadavků

Program hledá přípustné rozpisy denních a nočních dvanáctihodinových služeb. Uživatel může:

1. zadat lékaře, atestace, počty lékařů na službách, pravidla a počet procesů bez zásahu do kódu,
2. hledat všechny rozpisy, zadaný počet rozpisů, nebo hledat jen po zadaný čas,
3. výpočet zahájit, sledovat, pozastavit, obnovit, začít znovu a ukončit, i když procesy počítají,
4. změnit zadání během výpočtu a začít podle nového,
5. přečíst výsledek jako tabulku a po pádu zjistit z deníku, co dělaly procesy a vlákna,
6. zeptat se, proč lékař nemůže být na určité službě (funkce navíc).

## 3. Architektura

```mermaid
classDiagram
    Menu --> Computation : vytváří
    Menu --> Problem : načítá
    Computation --> Problem
    Computation "1" --> "1..*" Worker : spouští
    Worker --> Problem
    Problem "1" --> "1..*" Shift
    Problem "1" --> "*" RuleInterface
    RuleInterface <|-- ForbiddenRule
    RuleInterface <|-- OneShiftPerDayRule
    RuleInterface <|-- AfterNightRule
    RuleInterface <|-- CountRule
    RuleInterface <|-- ConsecutiveDaysRule
    RuleInterface <|-- ApartRule
    RuleInterface <|-- CompanionRule
    RuleInterface <|-- QualificationRule
    class RuleInterface {
        +is_met(schedule, shifts)
    }
    class Computation {
        +start()
        +pause()
        +resume()
        +stop(reason)
    }
    class Worker {
        +run()
    }
```

| Soubor | Úkol |
|---|---|
| `main.py` | spustí ovládání |
| `menu.py` | příkazy uživatele |
| `navod.txt` | text, který vypíše příkaz `navod` |
| `config.py` | načtení a kontrola zadání |
| `shift.py` | jedna služba |
| `rules.py` | pravidla |
| `search.py` | hledání rozpisů a rozdělení práce |
| `worker.py` | výpočetní proces |
| `computation.py` | řízení procesů a sběr výsledků |
| `diagnosis.py` | rozpory v zadání a otázka „proč ne?“ |
| `presentation.py` | výpis a uložení rozpisů |
| `log.py` | deník |

Použité návrhové vzory:

- **Rozhraní a polymorfismus:** hledání nezná konkrétní pravidla, jen volá `is_met`. Nové pravidlo je nová třída a jeden řádek v `RULE_CLASSES`.
- **Tovární metoda:** `create_rule` vytvoří pravidlo podle názvu v souboru.
- **Producent a konzument:** hlavní proces plní frontu úloh, pracovníci ji vyprazdňují. Opačným směrem jde fronta zpráv.
- **Ukončovací značka:** `None` na konci fronty říká pracovníkovi, že má skončit.

## 4. Běh aplikace

### Stavy výpočtu

```mermaid
stateDiagram-v2
    [*] --> Bezi : start
    Bezi --> Pozastaveno : pauza
    Pozastaveno --> Bezi : resume
    Bezi --> ZastavujeSe : konec, restart, časový limit
    Pozastaveno --> ZastavujeSe : konec, restart
    ZastavujeSe --> Ukonceno : procesy skončily
    Bezi --> Ukonceno : vše prohledáno, limit, pád procesu
    Pozastaveno --> Ukonceno : pád procesu
    Ukonceno --> [*]
```

### Průběh výpočtu

```mermaid
sequenceDiagram
    actor U as Uživatel
    participant H as Hlavní vlákno
    participant P as Vlákno posluchač
    participant W as Pracovníci
    U->>H: start
    H->>W: úlohy a None do fronty tasks
    H->>P: spustí vlákno
    W->>P: rozpisy a stavy frontou messages
    U->>H: pauza
    H->>W: running.clear()
    Note over W: každých 0,1 s se ptají running.is_set()
    U->>H: resume
    H->>W: running.set()
    W->>P: konec
    P->>U: výsledek a soubor s rozpisy
```

### Hledání

Zásobník obsahuje nedokončené rozpisy. V každém kroku se jeden vyjme, další služba se obsadí všemi možnými skupinami lékařů a do zásobníku se vrátí jen ty, které neporušují žádné pravidlo. Skupina se vytváří podle abecedy, proto se dvojice Adam a David neobjeví podruhé jako David a Adam.

Práce se dělí podle začátku rozpisu. Každá úloha má jiný začátek, takže dva procesy nikdy neprohledávají totéž. Úloh je víc než procesů, aby proces s lehkou úlohou nezahálel.

### Volba synchronizace

| Prostředek | K čemu slouží | Co by se stalo bez něj |
|---|---|---|
| `Process` | skutečně paralelní výpočet | vlákna by kvůli GIL počítala jen na jednom jádře |
| `Queue tasks` | rozdání úloh | procesy by nevěděly, co je volné |
| `Queue messages` | rozpisy a stavy pro hlavní proces | procesy nemají společnou paměť |
| `Value("q")` a `Lock found_lock` | počet nalezených a přesný limit | přičtení se může ztratit a limit překročit |
| `Event running` | pauza bez zatížení procesoru | pozastavený proces by dál zatěžoval procesor |
| `Event stopped` | ukončení | běžící úlohu by nešlo slušně zastavit |
| `threading.Lock state_lock` | stav mění dvě vlákna | pauza by mohla přepsat stav právě dokončeného výpočtu |

Pozastavený proces se po 0,1 sekundy ptá `running.is_set()` a mezitím spí. Metoda `wait()` se nepoužívá záměrně: kdyby někdo čekající proces násilně ukončil, `set()` by na něj čekal navždy (ověřeno pokusem). Zámek počítadla je samostatný, aby šel počet číst i po pádu procesu, který zámek držel.

Pořadí v metodě `stop` je důležité: nejdřív se zapne `stopped`, potom `running`. Pozastavený proces se tak probudí a hned zjistí, že má skončit. Procesy se připojují (`join`) až po vyprázdnění fronty zpráv, jinak by mohly čekat navzájem.

## 5. Rozhraní, protokoly a závislosti

- Vyzkoušeno na Pythonu 3.13. Program používá jen standardní knihovnu: `multiprocessing`, `threading`, `queue`, `json`, `os`, `sys`, `time`, `datetime`, `tempfile`, `unittest`.
- Knihovny třetích stran, externí služby, databáze ani síť se nepoužívají.
- Zpráva ve frontě `messages` je trojice (číslo pracovníka, druh, obsah). Druh je `rozpis`, `stav`, nebo `konec`.

## 6. Právní a licenční aspekty

Autorem všech částí včetně konfigurace, testů, diagramů a skriptů je Martin Veber, podíl AI je uveden v kapitole 1. Projekt vznikl pro výuku na SPŠE Ječná a slouží k výuce a hodnocení, jiné použití je možné jen se souhlasem autora. Neobsahuje převzaté knihovny. Pravidla jsou modelová a nemusí odpovídat zákoníku práce, program proto není určen pro skutečný provoz. Jména lékařů jsou smyšlená.

## 7. Konfigurace

Zadání je soubor JSON v kódování UTF-8 ve složce `config`.

| Položka | Povinná | Hodnota |
|---|---|---|
| `days` | ano | počet dní, aspoň 1 |
| `first_weekday` | ne | den v týdnu, kterým období začíná, jinak `Po` |
| `limit` | ano | počet hledaných rozpisů, nebo `null` |
| `timeout` | ano | nejdelší čas v sekundách bez pauz, nebo `null` |
| `processes` | ano | počet procesů, aspoň 1, doporučený je počet jader |
| `doctors` | ano | jméno bez mezer a seznam atestací |
| `staffing` | ano | počet lékařů (`size`) pro `denní` a `noční`, případně jen pro `weekdays`; pozdější řádek má přednost |
| `rules` | ano | seznam pravidel |
| `preferences` | ne | nezávazné přání, jméno a oblíbený druh služby |

Režimy: všechny rozpisy mají `limit` i `timeout` `null`, limit N má číslo v `limit`, timeout X má číslo v `timeout`. Obojí jde i spojit.

| Pravidlo `rule` | Povinné položky | Nepovinné položky | Význam |
|---|---|---|---|
| `forbidden` | `doctor` | `weekdays`, `kinds`, `weeks` | lékař tehdy nesmí sloužit |
| `one_shift_per_day` | | | nejvýš jedna služba denně |
| `after_night` | `doctors`, `forbidden_kind` | | co nesmí být den po noční |
| `count` | `doctor`, `every_week` | `minimum`, `maximum`, `kinds` | počet služeb každý týden (`true`), nebo za období (`false`) |
| `consecutive_days` | `doctor`, `maximum` | | nejvíc pracovních dní za sebou |
| `apart` | `doctors` | `weekdays` | nesmějí být spolu na službě |
| `companion` | `doctor`, `companions` | | smí sloužit jen s někým z uvedených |
| `qualification` | `qualification` | `minimum`, `kinds` | kolik lékařů s atestací musí být na službě |

Vynechaná nepovinná položka znamená všechny dny, služby nebo týdny. Dny jsou `Po`, `Út`, `St`, `Čt`, `Pá`, `So`, `Ne`, týdny se číslují od 1 a začínají pondělím.

## 8. Instalace, spuštění a ovládání

Viz [README.md](../README.md).

## 9. Chybové stavy

| Situace | Chování |
|---|---|
| soubor chybí, má chybu zápisu nebo jiné kódování než UTF-8 | vypíše se důvod a u chyby zápisu číslo řádku |
| překlep ve jménu, dni, pravidle nebo parametru | zadání se nenačte a vypíše se neznámá hodnota |
| chyba v novém zadání při `restart` | starý výpočet běží dál |
| některý den nejde obsadit nebo nejde splnit povinný počet služeb | výpočet se nespustí a vypíše se důvod |
| spadne nebo je ukončen pracovník | ostatní se ukončí a výsledek je označen jako neúplný |
| Ctrl+C | výpočet i program se ukončí |
| restart počítače | po novém spuštění ukáže příkaz `denik` poslední zapsanou činnost |

## 10. Ověření, testování a validace

Automatických testů je 23 a všechny prošly. Kontrolují hledání, načítání, chybná zadání, limit, časový limit, pauzu, ukončení během pauzy, násilně ukončený proces a otázku „proč ne?“.

| Situace | Výsledek | Jak byl ověřen |
|---|---|---|
| VO1 | 4 rozpisy | ručně: každý den jdou dva lékaři rozdělit 2 způsoby, 2 × 2 = 4 |
| VT2 | 4 066 278 rozpisů | stejné číslo dal nezávislý výpočet po dnech |
| VU3 | 10 různých rozpisů | nezávislý výpočet souhlasí pro 1 den (140) a 2 dny (8550) |
| O4V | 1 rozpis | test zvlášť kontroluje požadavky ze zadání |
| R5X | řešení neexistuje | v pátek zbývají 2 lékaři na 4 místa |

Test `test_split_work_loses_and_repeats_nothing` ověřuje, že se rozdělením práce žádný rozpis neztratí ani nezopakuje. Při měření verze 0.5 trvalo VT2 na 4 jádrech s jedním procesem 55 sekund a se čtyřmi 22 sekund.

## 11. Verze a známé problémy

| Verze | Změna |
|---|---|
| 0.1 | hledání všech rozpisů pro VO1 |
| 0.2 | pravidla jako třídy |
| 0.3 | více lékařů na službě, atestace |
| 0.4 | zadání ze souboru |
| 0.5 | více procesů |
| 0.6 | ovládání za běhu |
| 0.7 | časový limit a deník |
| 0.8 | období více týdnů, přání, kontrola neobsaditelného dne |
| 0.9 | otázka „proč ne?“ |
| 1.0 | dokumentace |
| 1.1 | zkrácení kódu, začátek období v libovolný den, kontrola povinných počtů |
| 1.2 | srozumitelnější výpisy, příkaz `pomoc`, návod pro uživatele |
| 1.3 | srozumitelná hláška u poškozeného zadání, autor v každém zdrojovém souboru |
| 1.4 | příkaz `navod` s postupem pro vlastní nemocnici |
| 1.5 | v příkazech nezáleží na velikosti písmen ani na háčcích a čárkách |
| 1.6 | jednodušší zápis dvou pravidel, text návodu v samostatném souboru |
| 1.7 | spadlý pracovník se pozná hned, i když ostatní počítají |

Známá omezení:

- Kontrola před výpočtem posuzuje každý den a každého lékaře zvlášť. Když si pravidla odporují složitěji, může hledání trvat velmi dlouho. Časový limit ho zastaví, ale neexistenci nedokáže.
- Program nezná služby před začátkem období.
- Když někdo násilně ukončí jen hlavní proces ve Správci úloh, výpočetní procesy zůstanou běžet a musí se ukončit také.
- Deník se po každé události předá operačnímu systému. Při výpadku proudu mohou chybět poslední řádky, které systém ještě nestihl uložit.
- „Poslední pondělí v měsíci“ se zadává číslem týdne.
- Při hledání s limitem dostávají přednost méně vytížení lékaři a přání. Výsledek není zaručeně nejspravedlivější možný.
- Ukládá se nejvýš prvních 1000 rozpisů, ostatní se jen počítají.
- Při hledání s limitem může každé spuštění najít jiné rozpisy, protože záleží na rychlosti procesů.
- Program nehlídá etiku, která není v zadání. Například VU3 nezakazuje denní službu hned po noční.
- Dva programy mohou běžet zároveň, mají oddělené fronty i složky, jen se dělí o procesor.

## 12. Databáze

Nepoužívá se.

## 13. Síť

Nepoužívá se.

## 14. Externí služby a hardware

Nepoužívají se.

## 15. Import a export dat

- **Import:** soubor JSON podle kapitoly 7.
- **Export rozpisů:** textový soubor UTF-8 ve složce `results`. Každý rozpis má číslo, služby po dnech a počty služeb každého lékaře.
- **Deník:** složka `logs`, pro každý výpočet podsložka a v ní soubor pro každé vlákno každého procesu. Řádek má tvar `čas | proces-vlákno | událost`.
