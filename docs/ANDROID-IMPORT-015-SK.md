# Android 0.1.5 – kandidát importu lokálnych poznatkov

## Doplnenie po prvom zostavení – initfix, 1. december 2026

Prvý build 0.1.5 prešiel vrátane ZIP kontroly, identity balíka, rastu versionCode a zhody podpisu s APK 0.1.4 v cache. Následne boli v zozname kopírovaných súborov nájdené dve staré chyby: medzera pred `vision_deterministic_flow_v3/ __init__.py` a chýbajúca prípona pri `sandbox_enforcement_v3/__init__`.

Aktuálne zdroje oba súbory normalizujú na `__init__.py`. Vision initializer navyše exportuje iba päť prítomných `VisionFlow*` implementácií, pretože pôvodné odkazy na `vision_router`, `vision_sanitizer` a `vision_flow` nemali príslušné súbory. Nevytvára sa náhrada za neimplementované triedy. V `schoolwork_reasoning_v3` sa používa existujúci `ReasoningNormalizer`; `ProblemNormalizer` zostáva kompatibilný alias. Táto oprava sama nezapája sandbox ani vision do hlavného runtime a nepreukazuje hotové rozpoznávanie obrazu.

Build pomocník kontroluje názvy a relatívne importy v zdrojoch aj správne initializer súbory v skutočnom APK payload. Opravený kandidát sa uloží ako `SIRIUS-GAMA-0.1.5-initfix-20261201-test.apk`; prvé APK zostáva zachované na porovnanie. Opravená revízia bola následne zostavená a odskúšaná na Redmi 13C; pozri aktuálny prehľad. Starší text nižšie opisuje pôvodnú prípravu importu.

Aktualizácia 1. decembra 2026: zostavenie initfix APK, inštalácia, import a offline odpoveď na Redmi sú potvrdené. [Výsledky a hranice](WORK-CHECKPOINT-20261201.md). Neoznačovať kandidáta za hotové vydanie alebo dokončený mobilný prenos cez sieť.

## Čo používateľ uvidí

Tlačidlo „Importovať“ otvorí systémový výber lokálneho súboru. Po výbere a overení JSON sa zobrazí jazyk, identita balíka a počty entít/vzťahov. Používateľ volí „Uložiť“ alebo „Zrušiť“. Náhľad sám nič neukladá. Pri nahradení existujúcej snímky sa zobrazia aj počty odoberaných údajov.

Schválený balík sa ukladá pod `App.user_data_dir/knowledge-packs`, oddelene od pribalených dát. Po opätovnom spustení sa načíta pre lokálne otázky bez pôvodného súboru a bez BETY. Dodané školské/vodné balíky naďalej poskytujú fallback. SK/EN dáta podporuje kontrakt; prirodzený router panela zatiaľ používa podporované slovenské otázky.

## Zapojenie

- `sirius_knowledge_exchange.py` je rovnaký kontrakt ako v otestovanej Windows BETA/GAMA. Entity, pôvodné texty hrán, atribúty a metadáta sa nestrácajú; `ma` a `má` majú odlišné ID a presná zhoda má prednosť.
- `sirius_pack_storage.py` overuje štruktúru, checksum, referencie a limity, odmieta únik cesty a vykonáva lokálny atomický import s uchovaním predchádzajúceho balíka.
- `gama_pack_import.py` vie pripraviť náhľad z cesty aj z bounded bajtov vybraného Android dokumentu. Schválenie je jednorazové, viazané na obsah, jazyk a očakávanú predchádzajúcu snímku, s platnosťou najviac 60 sekúnd. Kontroluje aktuálne oprávnenia.
- `gama_android_documents.py` používa `ACTION_OPEN_DOCUMENT`, `CATEGORY_OPENABLE`, príznak iba lokálnych súborov a prístup na čítanie. Nepotrebuje všeobecné čítanie celej pamäte. Výsledok `content://` sa číta cez duplikovaný deskriptor, ktorý sa zatvorí; URI sa neukladá ako trvalý zdroj. Súbor sa neinterpretuje ako kód. Natívne rozhranie sa načítava až pri výbere súboru.
- Výsledky natívneho callbacku sa odovzdávajú do Kivy cez Clock; neskoré, cudzie a duplicitné výsledky sa ignorujú. Počas výberu sa nevytvára druhý súbeh. Rozčítaný dokument pri návrate aplikácie nevykoná import bez náhľadu a potvrdenia.
- Pozastavenie aplikácie zneplatní čakajúci súhlas. Dáta doručené počas systémového výberu sa spracujú až po návrate. Ukončenie aplikácie odpojí callback a zahodí čakajúci import.
- Zachovaný je horný odstup 48 dp, režim klávesnice `below_target` a `fullscreen = 0`. Odpovede a náhľad sú posúvateľné.

## Čo je overené

Automatické testy používajú skutočnú logiku grafov a dočasné súbory vrátane reštartu samostatného procesu, odmietnutia, odobratia oprávnenia, expirácií, poškodenia, limitov a návratu k predchádzajúcej verzii. Android JNI, výber súboru a Kivy widgety sú v týchto testoch nahradené testovacími implementáciami. To nepreukazuje skutočné Android oprávnenia, natívne životné cykly, správne vykreslenie, klávesnicu ani inštaláciu APK.

Oprava neúplných viet v pôvodnom poznatku „slnko“ nie je súčasťou tohto kroku; prenášaný text sa nezlepšuje vymyslenými údajmi. Označenie zdroja sa zachová tak, ako bolo v dátach. Checksum nie je kryptografický podpis vydavateľa; importovať treba súbor známeho pôvodu. Šifrovaný mobil–PC transport sa nepridával.

## Zostavenie a živá skúška

Buildozer má kandidáta `0.1.5`, rovnaké `package.name` a `package.domain` ako 0.1.4 a požiadavky `python3,kivy,pyjnius`. Nepublikovať z toho nový release bez zostavenia a skúšky na telefóne.

Pripravený WSL pomocník používa iba predchádzajúci izolovaný build `/home/richard/gama-apk-test-20261129.IMiNrU`, overí manifest zdrojov a zachová jeho build cache aj staršie APK. Pôvodný `/home/richard/gama-android` nemení. Pri dostupných SDK nástrojoch preverí identitu balíka, verziu, arm64, oprávnenia, rast versionCode a podpis oproti starému APK v cache. Chýbajúce porovnanie s predchádzajúcim APK musí zostať otvorené; neodinštalovať funkčnú aplikáciu len preto, aby sa obchádzala chyba podpisu aktualizácie.

Na Redmi treba overiť aktualizáciu existujúcej inštalácie bez straty dát, výber lokálneho JSON, náhľad, Zrušiť/Uložiť, chybný súbor, dlhú odpoveď a klávesnicu. Potom vypnúť Wi-Fi aj mobilné dáta, ukončiť GAMU a znovu sa opýtať na uložený pojem bez ďalšieho importu. Nové neprenesené poznatky sa nesmú predstierať ako dostupné.

## Rozhrania podľa oficiálnej dokumentácie

- [Android: výber dokumentov a prístup k vybranému URI](https://developer.android.com/training/data-storage/shared/documents-files)
- [Android: OPEN_DOCUMENT a EXTRA_LOCAL_ONLY](https://developer.android.com/guide/components/intents-common)
- [python-for-android: bind/unbind výsledkov aktivity](https://python-for-android.readthedocs.io/en/latest/apis.html)
- [Kivy: user_data_dir a lifecycle aplikácie](https://kivy.org/doc/stable/api-kivy.app.html)
- [Kivy: zalamovanie a veľkosť textu](https://kivy.org/doc/stable/api-kivy.uix.label.html)
