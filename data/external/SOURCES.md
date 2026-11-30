# Data sources

## Main dataset (required source)
- **Global Findex 2025 (World Bank), individual-level survey**
  https://www.worldbank.org/en/publication/globalfindex
  Via "Download data", then "Individual-level data" (Microdata Library, catalog 7860, ref WLD_2024_FINDEX_v02_M, DOI https://doi.org/10.48529/bk9n-8r43)
  File: findex_microdata_2025_labelled_update112425.csv (144,090 rows, 199 columns). Downloaded: 28 Nov 2026. Not stored in this repo.

## Supporting datasets (country level)
- **Renewable energy share of total final energy consumption (%)**, World Bank, EG.FEC.RNEW.ZS
  https://data.worldbank.org/indicator/EG.FEC.RNEW.ZS
  File: renewable_share.csv. Downloaded: 28 Nov 2026
- **Energy intensity of primary energy (MJ per $2017 PPP GDP)**, World Bank, EG.EGY.PRIM.PP.KD
  https://data.worldbank.org/indicator/EG.EGY.PRIM.PP.KD
  File: energy_intensity.csv. Downloaded: 28 Nov 2026
- **Material footprint per capita (tonnes), SDG indicator 12.2.1**, UN SDG Global Database
  https://unstats.un.org/sdgs/dataportal/database
  File: material_footprint.xlsx (series EN_MAT_FTPRPC; ALP = all materials, FOF = fossil fuels; latest year 2022). Downloaded: 28 Nov 2026
  Note: this download contains regional totals only (no individual countries), so the app shows each country's energy intensity instead.

## Feature 2 prices
- File: prices.csv. Each row lists its own source link.
