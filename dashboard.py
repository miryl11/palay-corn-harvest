from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st


DATA_FILE = Path(__file__).with_name("palay_corn_area_harvested.csv")
CROP_COLUMN = "Ecosystem/Croptype"
PERIODS = ["Annual", "Semester 1", "Semester 2", "Quarter 1", "Quarter 2", "Quarter 3", "Quarter 4"]
CROPS = {
    "Palay": ["Palay", "Irrigated Palay", "Rainfed Palay"],
    "Corn": ["Corn", "White Corn", "Yellow Corn"],
}

st.set_page_config(page_title="Palay & Corn Harvest", page_icon="🌾", layout="wide")
st.html("""
<style>
.stApp [data-testid="stMainBlockContainer"] {max-width: 1440px; padding-top: 3rem;}
.harvest-header {background: #113f34; color: #fff; border-radius: 1rem;
                 padding: 1.6rem 2rem; margin-bottom: .65rem;}
.harvest-header h1 {color: #fff; padding: 0; margin: 0;}
.harvest-header p {color: #d0eadf; margin: .45rem 0 0;}
</style>
<header class="harvest-header">
  <h1>Palay &amp; Corn Harvest</h1>
  <p>Harvested area in hectares across the Philippines</p>
</header>
""")


@st.cache_data
def load_data(path):
    raw = pd.read_csv(path, skiprows=1)
    raw = raw.dropna(subset=[CROP_COLUMN, "Geolocation"])
    data = raw.melt(id_vars=[CROP_COLUMN, "Geolocation"], var_name="Period key", value_name="Hectares")
    dates = data.pop("Period key").str.extract(r"^(\d{4}) (Annual|Semester [12]|Quarter [1-4])$")
    data["Year"] = pd.to_numeric(dates[0]).astype("Int64")
    data["Period"] = dates[1]
    data["Hectares"] = pd.to_numeric(data["Hectares"], errors="coerce")
    geo = data["Geolocation"].str.strip()
    data["Area"] = geo.str.lstrip(".").str.strip()
    data["Level"] = geo.str.extract(r"^(\.*)", expand=False).str.len().map({
        0: "National", 2: "Region", 4: "Province",
    })
    return data.dropna(subset=["Year", "Period", "Level"])


data = load_data(DATA_FILE)
with st.sidebar:
    st.header("Filters")
    crop = st.selectbox("Crop", list(CROPS))
    category = st.selectbox("Crop type", CROPS[crop], key=f"type_{crop}")
    period = st.selectbox("Reporting period", PERIODS)
    level = st.selectbox("Geography level", ["National", "Region", "Province"])
    scope = data.loc[data[CROP_COLUMN].eq(category) & data["Period"].eq(period) & data["Level"].eq(level)]
    area = st.selectbox("Location", sorted(scope["Area"].unique()), key=f"location_{level}")

history = scope.loc[scope["Area"].eq(area), ["Year", "Hectares"]].sort_values("Year")
available = history.dropna(subset=["Hectares"])
if available.empty:
    st.info("No harvested-area values are available for these filters.")
    st.stop()

with st.sidebar:
    years = available["Year"].astype(int).tolist()
    year = st.selectbox("Snapshot year", sorted(years, reverse=True))

current = available.loc[available["Year"].eq(year), "Hectares"].iloc[0]
previous = available.loc[available["Year"].eq(year - 1), "Hectares"]
change = None
if not previous.empty and previous.iloc[0] > 0:
    change = f"{(current / previous.iloc[0] - 1):+.1%} vs. {year - 1}"
peak = available.loc[available["Hectares"].idxmax()]

st.subheader(area)
st.caption(f"{category} · {period} · {year} snapshot")
cards = st.columns(3)
cards[0].metric(f"{year} harvested area", f"{current:,.0f} ha", delta=change, border=True)
cards[1].metric(f"Peak reported area ({int(peak['Year'])})", f"{peak['Hectares']:,.0f} ha", border=True)
cards[2].metric("Years with reported data", f"{len(available)}", border=True)
st.caption("Blank values and '..' are treated as unavailable. National, regional and provincial figures use the rows supplied in the CSV.")

with st.container(border=True):
    st.subheader("Harvested area over time")
    chart = alt.Chart(history).encode(
        x=alt.X("Year:O", title=None, axis=alt.Axis(labelAngle=-45)),
        y=alt.Y("Hectares:Q", title="Hectares", scale=alt.Scale(zero=True)),
    )
    trend = chart.mark_line(color="#237e62", strokeWidth=3, invalid="break-paths-show-domains")
    observations = chart.mark_circle(color="#237e62", size=42).encode(
        tooltip=[alt.Tooltip("Year:O"), alt.Tooltip("Hectares:Q", format=",.0f")]
    )
    highlight = alt.Chart(history.loc[history["Year"].eq(year)]).mark_rule(
        color="#b27532", strokeDash=[5, 4]
    ).encode(x="Year:O")
    st.altair_chart((trend + observations + highlight).properties(height=320), width="stretch")

ranking_level = "Region" if level == "National" else level
ranking = data.loc[
    data[CROP_COLUMN].eq(category) & data["Period"].eq(period)
    & data["Level"].eq(ranking_level) & data["Year"].eq(year),
    ["Area", "Hectares"],
].dropna(subset=["Hectares"]).nlargest(10, "Hectares")
with st.container(border=True):
    st.subheader(f"Top {'regions' if ranking_level == 'Region' else 'provinces'} in the file")
    if ranking.empty:
        st.info(f"No {ranking_level.lower()} values are available for {period.lower()} {year}.")
    else:
        chart = alt.Chart(ranking).mark_bar(color="#358b73", cornerRadiusEnd=4).encode(
            x=alt.X("Hectares:Q", title="Hectares"),
            y=alt.Y("Area:N", title=None, sort="-x"),
            tooltip=[alt.Tooltip("Area:N", title="Location"), alt.Tooltip("Hectares:Q", format=",.0f")],
        )
        st.altair_chart(chart.properties(height=max(120, len(ranking) * 33)), width="stretch")

with st.expander("View historical data"):
    st.dataframe(history, hide_index=True, column_config={
        "Year": st.column_config.NumberColumn(format="%d"),
        "Hectares": st.column_config.NumberColumn(format="localized"),
    })
    st.download_button(
        "Download filtered data", history.to_csv(index=False),
        file_name="filtered_harvest_area.csv", mime="text/csv",
    )

