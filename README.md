# Hidden Class – render

Vyrába kreslené reely pre stránku Hidden Class na bezplatných strojoch GitHub Actions. Jeden reel robí jeden obyčajný stroj, trvá to asi päť minút.

- V repozitári nie je žiadny kľúč ani heslo. Stroj dostane úlohu od stránky až potom, čo jej GitHub potvrdí (OIDC), že ide o beh tohto workflowu.
- Hotové video a náhľadovka sa uložia do konceptu vydania (draft release) daného behu, ktorý nie je verejný.
- Beh spúšťa len stránka.

## `engine2d` – stavebnica

| súbor | čo robí |
|---|---|
| `ink.py` | kostra a tvár postavy, perá, titulky |
| `cast.py` | ľudia, príšery a živé veci |
| `things.py` | veci; `learn()` pridá novú vec z obyčajných údajov |
| `stage.py` | miesta |
| `acts.py` | pohyby |
| `film.py` | réžia: kto kde stojí, čo robí kamera, kedy sa strihá |
| `voice.py`, `sound.py` | hlasy (Kokoro) a časy slov, zvuky, hudba |
| `cover.py` | náhľadovka |
| `writer.py` | zadania pre AI, ktorá píše príbeh, a kontrola toho, čo napísala |
| `make.py` | `python make.py pribeh.json priecinok` – z príbehu hotový reel |
| `reel.py` | to isté pre stránku: úloha, hlásenia o priebehu, uloženie |

## Skúšky

- `chain` – celá výroba so stránkou, ktorá na chvíľu vypadne, s AI, ktorá odpovedá zle, a s GitHubom, ktorý odmietne video. Režim `limit`: AI stránky je minutá a príbeh píše otvorený model priamo na stroji.
- `writer` – otvorený model napíše niekoľko príbehov z ukážkových nápadov a nakreslí ich; výsledky sú vo vetve `writer-results`.

Písma: Lilita One (OFL), Permanent Marker (Apache 2.0). Hlasy: Kokoro (Apache 2.0). Stojany a staršie 3D epizódy sú v histórii repozitára.
