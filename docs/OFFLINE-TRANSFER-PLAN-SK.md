# GAMA – plán offline prenosu poznatkov

> Stav k 1. decembru 2026: lokálny import a offline čítanie boli overené na Redmi 13C. Ďalší bod je jednoduché „Prevziať poznatky z BETY“ bez ručného kopírovania a hľadania súborov. [Aktuálny prehľad](WORK-CHECKPOINT-20261201.md).

Rozhodnutie Richarda z 29. novembra 2026. Ide o postupné overovanie a zavádzanie, nie o hotové funkcie ani záväzný termín. Aktuálny stav a výsledky sú v [pracovnom prehľade](WORK-CHECKPOINT-20261129.md).

## Požiadavky

- Entity nedopisovať jednotlivo do programu. Nadviazať na existujúce Knowledge Packs a PackManager; pripraviť hromadný export podporovaných poznatkov BETY.
- Prenos medzi mobilom a PC má fungovať cez dostupné miestne spojenie aj bez internetu. Internetová vetva Envoy a miestny most sú odlišné funkcie.
- Pri úplnom odpojení zariadení sa nové poznatky neprenášajú. Už prijaté a schválene uložené poznatky má GAMA používať samostatne offline aj po reštarte.
- Kompatibilné poznatkové balíky aktualizovať bez nového APK. Zmena aplikácie alebo nepodporovaný formát môže vyžadovať novú verziu aplikácie.
- Zachovať vlastnú offline architektúru bez cudzieho LLM. Prenos uložených faktov neoznačovať za všeobecné porozumenie.

## Poradie overovania v izolovaných kópiách

1. **Formát a export.** Porovnať BETA grafy s GAMA PackManagerom. Zachovať identifikátory, vzťahy, jazyk, verziu a dostupné zdroje. Zdroj, ktorý chýba, nevymýšľať. Vylúčiť súkromné údaje, kľúče a logy. Evidovať počty prenesených a vynechaných záznamov, dôvody vynechania a nepodporované štruktúry.
2. **Malý bezpečný prenos bez internetu.** Začať neškodným skúšobným údajom. Navrhnúť autentifikované a šifrované spojenie mobil–PC. Existujúci loopback HTTP iba neotvárať do LAN. Overiť zariadenie, oprávnenia a súhlas viazaný na konkrétnu požiadavku, účel a cieľ.
3. **Trvalé uloženie a odpojenie.** Odlišovať súhlas na odoslanie, sprístupnenie výsledku a trvalé uloženie. Po schválenom uložení vypnúť Wi-Fi aj mobilné dáta, zavrieť a znovu otvoriť GAMU. Overiť rovnaký uložený fakt a jeho dostupný zdroj. Neprenesený údaj sa nesmie predstierať ako dostupný.
4. **Import bez APK.** Kontrolovať formát, veľkosť, verziu, integritu a dôveryhodnosť pôvodu. Samotný kontrolný súčet nie je dôkaz pôvodu. Použiť atomický zápis a zachovať funkčný predchádzajúci balík pri chybe. Otestovať poškodenie, nekompatibilitu, duplicity, kolízie ID, prerušenie, opakovaný import a návrat k predchádzajúcej verzii.
5. **Rozšírenie rozsahu.** Po malom balíku overiť väčší podporovaný výber a dohodnutý rozsah SK/EN. Skúšať rôzne entity a vzťahy, nejednoznačnosť, chýbajúcu odpoveď, pamäť a načítanie. Nepridávať osobitný kód iba pre slnko alebo inú testovaciu entitu.
6. **Zavedenie.** Po dôkazoch dodať samostatné patche a presné PowerShell príkazy, aktualizovať príslušné originály a GitHub dokumentáciu. Nový APK pripraviť pri zmene aplikácie; ďalšie kompatibilné znalosti distribuovať dátovým balíkom.

## Negatívne skúšky a kritériá

Overiť odmietnutie, vypršanie súhlasu, zmenu požiadavky po potvrdení, nesprávne zariadenie, chýbajúce a odobraté oprávnenie, opakované použitie potvrdenia, odpojenie počas prenosu a nedostupnú BETU. Bez oprávnenia a platného súhlasu sa chránený údaj nesmie sprístupniť ani uložiť.

Osobitne skúšať miestne spojenie bez internetu a úplné odpojenie. Pri každom probléme viesť register: súbor/modul, chyba, zmena, overené výsledky, zlyhania a neotestované správanie. Spojenie mobil–PC ani hromadný import dnes nepovažovať za dokončené.
