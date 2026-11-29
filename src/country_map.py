"""Feature 3 background: one row per country with its SDG 12 resource figures."""
import pandas as pd
import pycountry

from src.config import DATA_CLEAN, DATA_EXTERNAL


def latest_value(path, name):
    """World Bank file: keep each country's most recent non-empty year."""
    df = pd.read_csv(path, skiprows=4)
    years = [c for c in df.columns if c.strip().isdigit()]
    values = df[years].apply(pd.to_numeric, errors="coerce").ffill(axis=1).iloc[:, -1]
    return pd.DataFrame({"economycode": df["Country Code"], name: values})


def to_iso3(code):
    """UN number code (Nigeria = 566) to 3-letter code (NGA). Regions give None."""
    country = pycountry.countries.get(numeric=str(int(code)).zfill(3))
    return country.alpha_3 if country else None


def material():
    """UN SDG 12.2.1 file: material and fossil-fuel footprint per person, 2022."""
    m = pd.read_excel(DATA_EXTERNAL / "material_footprint.xlsx")
    m = m[(m["SeriesCode"] == "EN_MAT_FTPRPC") & (m["TimePeriod"] == 2022)
          & (m["Type of product"].isin(["ALP", "FOF"]))].copy()
    m["Value"] = pd.to_numeric(m["Value"], errors="coerce")
    m = m.pivot_table(index="GeoAreaCode", columns="Type of product", values="Value", aggfunc="first").reset_index()
    m["economycode"] = m["GeoAreaCode"].map(to_iso3)
    m = m.dropna(subset=["economycode"])
    m = m.rename(columns={"ALP": "material_footprint_pc", "FOF": "fossil_footprint_pc"})
    return m[["economycode", "material_footprint_pc", "fossil_footprint_pc"]]


def main():
    keep = pd.read_csv(DATA_CLEAN / "country_readiness.csv")[["economy", "economycode"]]
    out = (keep
           .merge(latest_value(DATA_EXTERNAL / "renewable_share.csv", "renewable_share"), on="economycode", how="left")
           .merge(latest_value(DATA_EXTERNAL / "energy_intensity.csv", "energy_intensity"), on="economycode", how="left")
           .merge(material(), on="economycode", how="left"))
    out.to_csv(DATA_CLEAN / "country_context.csv", index=False)
    print(out.shape)
    print(out.isna().sum())
    print(out[out["economycode"] == "NGA"])


if __name__ == "__main__":
    main()