# Hidden Class – render

Kreslí 3D epizódy pre stránku Hidden Class na bezplatných strojoch GitHub Actions.

- V repozitári nie je žiadny kľúč ani heslo. Stroj dostane úlohu od stránky až potom, čo jej GitHub potvrdí (OIDC), že ide o beh tohto workflowu.
- Hotové video sa uloží do konceptu vydania (draft release) daného behu, ktorý nie je verejný.
- Beh spúšťa len stránka.
- `pipeline/produce3d.py` je program, ktorý kreslí (ten istý súbor, ktorý stránka posiela strojom). Keď je tu, stroje ho použijú namiesto
  verzie zo stránky, takže novší engine funguje hneď, aj keď sa stránka ešte nenahrala znova. Úlohu (JOB) dáva vždy stránka.
- `selftest` (workflow) vyskúša celý engine na ukážkovom príbehu bez stránky; snímky a video sú vo vetve `selftest-results`.

