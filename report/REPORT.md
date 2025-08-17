# Rapport: Hubnetwerk Optimalisatie

Dit document bevat de samenvatting van het probleem, de parameters, de intuïtieve methode, het GLP-model en de uitgebreide versie met tijdsrestrictie en upgrades. Tekst is overgenomen uit de aangeleverde rapportage en licht herformat voor Markdown.

## 2 Parameters
- `n / N`: aantal plaatsen en de set van plaatsen
- `w_ij`: aantal pakketten van i naar j
- `c_ij`: basis kosten (EUR) voor één pakket van i naar j
- `χ` (CHI): multiplier ophalen
- `α` (ALPHA): multiplier transporteren (hub-hub)
- `δ` (DELTA): multiplier bezorgen
- `f_i`: vaste kosten om hub op i te openen

Route (i → k → l → j) kost: `χ·c_ik + α·c_kl + δ·c_lj`.

## 3 Intuïtieve oplossing
Hubscore (idee):
```
hubscore_i = centraliteit_i × totale_pakketstroom_i / kosten_i
```
- Afstandsmatrix gebaseerd op inverse pakketstroom
- Centraliteit ~ hoe vaak knoop k op kortste paden i→j ligt
- Totale pakketstroom_i = Σ_j (w_ij + w_ji)
- Selecteer top-m knopen per m en evalueer totale kosten:
```
Totale kosten(H_m) = Σ_{k∈H_m} f_k + Σ_{i≠j} w_ij · min_{k,l∈H_m} (χ·c_ik + α·c_kl + δ·c_lj)
```

## 4 Geheeltallig lineair programmeren (GLP)
Variabelen:
- `x_i k l j ∈ {0,1}` route i→k→l→j gebruikt
- `y_i j ∈ {0,1}` i gekoppeld aan hub j (y_k k = hub k open)

Doelfunctie:
```
min Σ_{i,k,l,j} w_ij x_i k l j (χ c_ik + α c_kl + δ c_lj) + Σ_k f_k y_k k
```
Belangrijkste voorwaarden (beknopt):
- Toewijzing: Σ_k y_i k = 1 ∀ i
- Route-activering: x_i k l j ≥ y_i k + y_j l − 1
- Zelfroute: x_k k k k ≤ y_k k
- Koppeling: y_i k ≤ y_k k

## 5 Uitbreiding van het model
Nieuwe parameters: tijd `t_ij`, sorteertijd `h`, bespaarde tijd `H`, maximum route-tijd `M`, upgrade-kosten `F_i`.
Extra variabelen voor gedeelde hubs en upgrades (`p_i k j`, `q_i k j`). Uitbreide doelfunctie voegt `q_k k k · F_k` toe. Tijdrestrictie garandeert dat transporttijd plus (drukte-afhankelijke) hub-sorteertijd ≤ M.

## 6–8 Analyse, Discussie en Conclusie
Overzicht van resultaten, vergelijking intuïtieve methode vs GLP, invloed van tijdsrestricties en upgrades, en aanbevelingen.

Voor de volledige details raadpleeg de originele tekst die in deze repository is opgenomen. 