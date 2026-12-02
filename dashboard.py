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
hectare_change = "—"
if not previous.empty:
    hectare_change = f"{current - previous.iloc[0]:+,.0f} ha"
if not previous.empty and previous.iloc[0] > 0:
    change = f"{(current / previous.iloc[0] - 1):+.1%} vs. {year - 1}"
peak = available.loc[available["Hectares"].idxmax()]

st.subheader(area)
st.caption(f"{category} · {period} · {year} snapshot")
cards = st.columns(3)
cards[0].metric(f"{year} harvested area", f"{current:,.0f} ha", delta=change, border=True)
cards[1].metric(f"Peak reported area ({int(peak['Year'])})", f"{peak['Hectares']:,.0f} ha", border=True)
cards[2].metric("Years with reported data", f"{len(available)}", border=True)
benchmark = available.loc[available["Year"].between(year - 5, year - 1), "Hectares"]
national = data.loc[
    data[CROP_COLUMN].eq(category) & data["Period"].eq(period)
    & data["Level"].eq("National") & data["Year"].eq(year),
    "Hectares",
].dropna()
details = st.columns(2 if level == "National" else 3)
details[0].metric("Change from prior year", hectare_change, border=True)
details[1].metric(
    "Difference from prior five-year average",
    f"{current - benchmark.mean():+,.0f} ha" if not benchmark.empty else "—",
    help=f"Uses {len(benchmark)} of the five preceding years for the same reporting period.",
    border=True,
)
if level != "National":
    share = f"{current / national.iloc[0]:.1%}" if not national.empty and national.iloc[0] > 0 else "—"
    details[2].metric("Share of Philippine harvested area", share, border=True)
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

with st.container(border=True):
    st.subheader("Compare locations over time")
    comparison_level = st.selectbox(
        "Comparison geography", ["Region", "Province"], index=int(level == "Province"),
    )
    comparison_scope = data.loc[
        data[CROP_COLUMN].eq(category) & data["Period"].eq(period)
        & data["Level"].eq(comparison_level),
        ["Area", "Year", "Hectares"],
    ]
    locations = sorted(comparison_scope.dropna(subset=["Hectares"])["Area"].unique())
    defaults = ([area] if area in locations else []) + [location for location in locations if location != area]
    selected = st.multiselect(
        "Locations to compare", locations, default=defaults[:2], max_selections=4,
        key=f"comparison_{comparison_level}",
    )
    comparison_mode = st.radio("Comparison scale", ["Hectares", "Indexed growth"], horizontal=True)
    comparison = comparison_scope.loc[comparison_scope["Area"].isin(selected)].copy()
    if len(selected) < 2:
        st.info("Select at least two locations to compare.")
    else:
        value_column = "Hectares"
        if comparison_mode == "Indexed growth":
            positive = comparison.loc[comparison["Hectares"].gt(0)]
            shared = positive.groupby("Year")["Area"].nunique()
            shared_years = shared.loc[shared.eq(len(selected))]
            if shared_years.empty:
                st.info("The selected locations have no shared year with positive harvested area.")
                comparison = comparison.iloc[:0]
            else:
                baseline_year = shared_years.index.min()
                baseline = positive.loc[positive["Year"].eq(baseline_year)].set_index("Area")["Hectares"]
                comparison = comparison.loc[comparison["Year"].ge(baseline_year)].copy()
                value_column = "Harvested area index"
                comparison[value_column] = comparison["Hectares"] / comparison["Area"].map(baseline) * 100
                st.caption(f"Each location starts at 100 in {baseline_year}, the first shared year with positive data.")
        if not comparison.empty:
            chart = alt.Chart(comparison).mark_line(
                point=True, invalid="break-paths-show-domains",
            ).encode(
                x=alt.X("Year:O", axis=alt.Axis(labelAngle=-45)),
                y=alt.Y(f"{value_column}:Q"),
                color=alt.Color("Area:N", title="Location"),
                tooltip=["Area:N", "Year:O", alt.Tooltip(f"{value_column}:Q", format=",.1f")],
            )
            st.altair_chart(chart.properties(height=320), width="stretch")

with st.container(border=True):
    st.subheader("Quarterly harvest patterns")
    quarters = PERIODS[3:]
    seasonal = data.loc[
        data[CROP_COLUMN].eq(category) & data["Level"].eq(level)
        & data["Area"].eq(area) & data["Period"].isin(quarters),
        ["Year", "Period", "Hectares"],
    ].copy()
    seasonal["Reported area"] = seasonal["Hectares"].map(lambda value: f"{value:,.2f} ha", na_action="ignore").fillna("Unavailable")
    heatmap = alt.Chart(seasonal).encode(
        x=alt.X("Year:O", axis=alt.Axis(labelAngle=-45)),
        y=alt.Y("Period:O", title=None, sort=quarters),
        tooltip=["Year:O", "Period:O", "Reported area:N"],
    )
    missing = heatmap.transform_filter("!isValid(datum.Hectares)").mark_rect(color="#d9d9d9")
    reported = heatmap.transform_filter("isValid(datum.Hectares)").mark_rect().encode(
        color=alt.Color("Hectares:Q", scale=alt.Scale(scheme="greens", domainMin=0)),
    )
    st.altair_chart((missing + reported).properties(height=150), width="stretch")
    st.caption("Gray cells indicate unavailable data.")

with st.container(border=True):
    st.subheader(f"{crop} harvested area by type")
    mix_mode = st.radio("Breakdown scale", ["Hectares", "Percentage"], horizontal=True)
    components = CROPS[crop][1:]
    mix = data.loc[
        data[CROP_COLUMN].isin(components) & data["Period"].eq(period)
        & data["Level"].eq(level) & data["Area"].eq(area),
        ["Year", CROP_COLUMN, "Hectares"],
    ].rename(columns={CROP_COLUMN: "Crop type"})
    counts = mix.groupby("Year")["Hectares"].transform("count")
    mix["Hectares"] = mix["Hectares"].where(counts.eq(len(components)))
    totals = mix.groupby("Year")["Hectares"].transform("sum")
    mix["Share"] = mix["Hectares"] / totals.where(totals.gt(0))
    percentage = mix_mode == "Percentage"
    value_column = "Share" if percentage else "Hectares"
    reported_total = data.loc[
        data[CROP_COLUMN].eq(crop) & data["Period"].eq(period) & data["Level"].eq(level)
        & data["Area"].eq(area) & data["Year"].eq(year),
        "Hectares",
    ].dropna()
    if not reported_total.empty:
        st.caption(f"{year} reported {crop.lower()} total · {reported_total.iloc[0]:,.0f} ha")
    if mix[value_column].notna().any():
        chart = alt.Chart(mix).mark_bar().encode(
            x=alt.X("Year:O", axis=alt.Axis(labelAngle=-45)),
            y=alt.Y(f"{value_column}:Q", stack="zero", axis=alt.Axis(format="%" if percentage else "~s")),
            color=alt.Color("Crop type:N", scale=alt.Scale(domain=components, range=["#237e62", "#b27532"])),
            tooltip=["Year:O", "Crop type:N", alt.Tooltip(f"{value_column}:Q", format=".1%" if percentage else ",.2f")],
        )
        st.altair_chart(chart.properties(height=300), width="stretch")
        st.caption("The chart uses years with both crop types reported. Percentages use their combined area.")
    else:
        st.info("No crop-type breakdown is available for these filters.")

with st.container(border=True):
    st.subheader("Biggest gains and declines")
    st.caption(f"{ranking_level} locations in the file · {period} · {year - 1} to {year}")
    changes = data.loc[
        data[CROP_COLUMN].eq(category) & data["Period"].eq(period)
        & data["Level"].eq(ranking_level) & data["Year"].isin([year - 1, year]),
        ["Area", "Year", "Hectares"],
    ].pivot(index="Area", columns="Year", values="Hectares").reindex(columns=[year - 1, year]).dropna()
    change_column = "Change in hectares"
    changes[change_column] = changes[year] - changes[year - 1]
    extremes = pd.concat([
        changes.loc[changes[change_column].gt(0)].nlargest(5, change_column),
        changes.loc[changes[change_column].lt(0)].nsmallest(5, change_column),
    ]).reset_index()
    if extremes.empty:
        message = "No locations reported values in both years." if changes.empty else "Harvested area was unchanged for locations with values in both years."
        st.info(message)
    else:
        chart = alt.Chart(extremes[["Area", change_column]]).mark_bar().encode(
            x=alt.X(f"{change_column}:Q"),
            y=alt.Y("Area:N", title=None, sort="-x"),
            color=alt.condition(alt.datum[change_column] > 0, alt.value("#237e62"), alt.value("#a64d38")),
            tooltip=[alt.Tooltip("Area:N", title="Location"), alt.Tooltip(f"{change_column}:Q", format="+,.2f")],
        )
        st.altair_chart(chart.properties(height=max(120, len(extremes) * 33)), width="stretch")

with st.expander("View historical data"):
    st.dataframe(history, hide_index=True, column_config={
        "Year": st.column_config.NumberColumn(format="%d"),
        "Hectares": st.column_config.NumberColumn(format="localized"),
    })
    st.download_button(
        "Download filtered data", history.to_csv(index=False),
        file_name="filtered_harvest_area.csv", mime="text/csv",
    )

