from io import BytesIO
from urllib.request import urlopen
from zipfile import BadZipFile

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import (
    ConfusionMatrixDisplay, accuracy_score, auc, classification_report,
    confusion_matrix, mean_squared_error, r2_score, roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import label_binarize
from sklearn.tree import DecisionTreeClassifier


st.set_page_config(page_title="Palay & Corn Harvest", page_icon="🌾", layout="wide")
st.title("Palay and Corn Harvest in the Philippines")


WORKBOOK_URL = (
    "https://raw.githubusercontent.com/miryl11/Palay/main/"
    "Palay-and-Corn-Area-Harvested-in-Hectares-by-Ecosystem-Croptype-Quarter-"
    "Semester-Region-and-Province-1987-2026%20(1).xlsx"
)



@st.cache_data(ttl=3600)
def load_data():
    with urlopen(WORKBOOK_URL, timeout=20) as response:
        raw = pd.read_excel(BytesIO(response.read()), header=1, engine="openpyxl")
    raw.columns = raw.columns.str.strip()
    for year in range(1987, 2027):
        column = f"{year} Annual"
        raw[column] = pd.to_numeric(raw[column], errors="coerce")
    return raw


def render(panel):
    figure = plt.gcf()
    panel.pyplot(figure)
    plt.close(figure)


try:
    df = load_data()
except (OSError, ValueError, KeyError, ImportError, BadZipFile) as error:
    st.error(f"Could not load the harvest workbook. {error}")
    st.stop()

st.caption(f"Harvested area by location in hectares · [Palay and corn workbook]({WORKBOOK_URL})")
history, classification, regression, forecasting = st.tabs(
    ["Historical harvested area", "Classification models", "Regression models", "Prediction & Forecasting"]
)
overview, distribution = history.columns(2)
palay, corn = history.columns(2)
palay_hist, corn_hist = history.columns(2)

plot_data = df[df['Geolocation'] != 'PHILIPPINES'].dropna(subset=['1987 Annual', '2025 Annual'])

plt.figure(figsize=(10, 6))
sns.scatterplot(
    data=plot_data,
    x='1987 Annual',
    y='2025 Annual',
    hue='Ecosystem/Croptype',
    style='Ecosystem/Croptype',
    s=100
)

plt.title('Area Harvested (Hectares): 1987 Annual vs. 2025 Annual')
plt.xlabel('Area Harvested in 1987 (Hectares)')
plt.ylabel('Area Harvested in 2025 (Hectares)')
plt.grid(True, linestyle='--', alpha=0.5)
plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
plt.tight_layout()
render(overview)

regional_df = df[df['Geolocation'] != 'PHILIPPINES'][['Ecosystem/Croptype', 'Geolocation', '2025 Annual']]

pivoted_df = regional_df.pivot_table(index='Geolocation', columns='Ecosystem/Croptype', values='2025 Annual', aggfunc='mean').reset_index()

pivoted_df = pivoted_df.dropna(subset=['Irrigated Palay', 'Rainfed Palay'])

plt.figure(figsize=(10, 8))
sns.scatterplot(
    data=pivoted_df,
    x='Irrigated Palay',
    y='Rainfed Palay',
    s=120,
    color='teal',
    edgecolor='black',
    alpha=0.8
)

for i, row in pivoted_df.iterrows():
    if row['Irrigated Palay'] > 100000 or row['Rainfed Palay'] > 50000:
        # Clean up geolocation name slightly for the label (e.g. remove leading dots)
        label = row['Geolocation'].lstrip('.')
        plt.text(row['Irrigated Palay'] + 2000, row['Rainfed Palay'] + 1000, label, fontsize=8, alpha=0.8)

plt.title('Comparison of Ecosystems (2025 Annual): Irrigated vs. Rainfed Palay')
plt.xlabel('Irrigated Palay Area (Hectares)')
plt.ylabel('Rainfed Palay Area (Hectares)')
plt.grid(True, linestyle='--', alpha=0.5)
plt.tight_layout()
render(palay)

corn_df = df[df['Geolocation'] != 'PHILIPPINES'][['Ecosystem/Croptype', 'Geolocation', '2025 Annual']]

pivoted_corn = corn_df.pivot_table(index='Geolocation', columns='Ecosystem/Croptype', values='2025 Annual', aggfunc='mean').reset_index()

pivoted_corn = pivoted_corn.dropna(subset=['White Corn', 'Yellow Corn'])

plt.figure(figsize=(10, 8))
sns.scatterplot(
    data=pivoted_corn,
    x='White Corn',
    y='Yellow Corn',
    s=120,
    color='orange',
    edgecolor='black',
    alpha=0.8
)

for i, row in pivoted_corn.iterrows():
    if row['White Corn'] > 30000 or row['Yellow Corn'] > 50000:
        label = row['Geolocation'].lstrip('.')
        plt.text(row['White Corn'] + 1500, row['Yellow Corn'] + 1500, label, fontsize=8, alpha=0.8)

plt.title('Comparison of Corn Ecosystems (2025 Annual): White vs. Yellow Corn')
plt.xlabel('White Corn Area (Hectares)')
plt.ylabel('Yellow Corn Area (Hectares)')
plt.grid(True, linestyle='--', alpha=0.5)
plt.tight_layout()
render(corn)

hist_df = df[(df['Geolocation'] != 'PHILIPPINES') & (df['Ecosystem/Croptype'].isin(['Palay', 'Corn']))]

plt.figure(figsize=(12, 6))
sns.histplot(
    data=hist_df,
    x='2025 Annual',
    hue='Ecosystem/Croptype',
    element='step',
    stat='count',
    common_norm=False,
    bins=20,
    alpha=0.6,
    palette=['#1f77b4', '#ff7f0e']
)

plt.title('Distribution of Annual Harvested Area (2025) for Palay and Corn')
plt.xlabel('Harvested Area (Hectares)')
plt.ylabel('Count of Regions/Provinces')
plt.grid(True, linestyle='--', alpha=0.5)
plt.tight_layout()
render(distribution)

palay_sub_df = df[(df['Geolocation'] != 'PHILIPPINES') & (df['Ecosystem/Croptype'].isin(['Irrigated Palay', 'Rainfed Palay']))]

plt.figure(figsize=(12, 6))
sns.histplot(
    data=palay_sub_df,
    x='2025 Annual',
    hue='Ecosystem/Croptype',
    element='step',
    stat='count',
    common_norm=False,
    bins=20,
    alpha=0.6,
    palette=['#008080', '#cd5c5c']
)

plt.title('Distribution of Annual Harvested Area (2025) for Irrigated vs. Rainfed Palay')
plt.xlabel('Harvested Area (Hectares)')
plt.ylabel('Count of Regions/Provinces')
plt.grid(True, linestyle='--', alpha=0.5)
plt.tight_layout()
render(palay_hist)

corn_sub_df = df[(df['Geolocation'] != 'PHILIPPINES') & (df['Ecosystem/Croptype'].isin(['White Corn', 'Yellow Corn']))]

plt.figure(figsize=(12, 6))
sns.histplot(
    data=corn_sub_df,
    x='2025 Annual',
    hue='Ecosystem/Croptype',
    element='step',
    stat='count',
    common_norm=False,
    bins=20,
    alpha=0.6,
    palette=['#ffa500', '#ffd700']
)

plt.title('Distribution of Annual Harvested Area (2025) for White vs. Yellow Corn')
plt.xlabel('Harvested Area (Hectares)')
plt.ylabel('Count of Regions/Provinces')
plt.grid(True, linestyle='--', alpha=0.5)
plt.tight_layout()
render(corn_hist)

ecosystem_categories = ['Irrigated Palay', 'Rainfed Palay', 'White Corn', 'Yellow Corn']
regional_data = df[(df['Geolocation'] != 'PHILIPPINES') & (df['Ecosystem/Croptype'].isin(ecosystem_categories))]

summary_stats = regional_data.groupby('Ecosystem/Croptype')['2025 Annual'].sum().reset_index()

fig, axes = plt.subplots(1, 2, figsize=(16, 7))

sns.barplot(
    data=summary_stats,
    x='Ecosystem/Croptype',
    y='2025 Annual',
    ax=axes[0],
    palette='muted',
    hue='Ecosystem/Croptype',
    legend=False
)
axes[0].set_title('Total Harvested Area by Ecosystem (2025 Annual)', fontsize=14)
axes[0].set_xlabel('Ecosystem / Crop Type', fontsize=12)
axes[0].set_ylabel('Total Area (Hectares)', fontsize=12)
axes[0].grid(axis='y', linestyle='--', alpha=0.5)

axes[1].pie(
    summary_stats['2025 Annual'],
    labels=summary_stats['Ecosystem/Croptype'],
    autopct='%1.1f%%',
    startangle=140,
    colors=sns.color_palette('muted', len(ecosystem_categories))
)
axes[1].set_title('Distribution Share of Harvested Area (2025 Annual)', fontsize=14)

plt.tight_layout()
render(history)


history.caption("The bar and pie charts sum all location rows except PHILIPPINES, as in the notebook. "
                "These sums are separate from the published national totals.")

# Notebook cells 12–16 use a 75/25 split of rows with seed 42.
model_df = df.loc[~df["Geolocation"].isin(["PHILIPPINES", ".."])].copy()
reported_2026 = model_df["2026 Annual"].dropna()
annual = [f"{year} Annual" for year in range(1987, 2027)]
model_df[annual] = model_df[annual].fillna(0.0)

features_m1 = [f"{yr} Annual" for yr in range(1987, 2024)]
X1 = model_df[features_m1]
y1 = model_df['2025 Annual']

X1_train, X1_test, y1_train, y1_test = train_test_split(X1, y1, test_size=0.25, random_state=42)

rf_regressor = RandomForestRegressor(n_estimators=100, random_state=42)
rf_regressor.fit(X1_train, y1_train)
y1_pred = rf_regressor.predict(X1_test)

features_m2 = [f"{yr} Annual" for yr in range(1987, 2026)]
X2 = model_df[features_m2]
y2 = model_df['2026 Annual']

X2_train, X2_test, y2_train, y2_test = train_test_split(X2, y2, test_size=0.25, random_state=42)

ridge_reg = Ridge(alpha=1.0)
ridge_reg.fit(X2_train, y2_train)
y2_pred = ridge_reg.predict(X2_test)

model_df = model_df.dropna(subset=['Ecosystem/Croptype'])

model_df['is_palay'] = model_df['Ecosystem/Croptype'].str.contains('Palay', case=False, na=False).astype(int)

features_m3 = ['2018 Annual', '2019 Annual', '2020 Annual', '2021 Annual', '2022 Annual', '2023 Annual']
X3 = model_df[features_m3]
y3 = model_df['is_palay']

X3_train, X3_test, y3_train, y3_test = train_test_split(X3, y3, test_size=0.25, random_state=42)

dt_classifier = DecisionTreeClassifier(max_depth=4, random_state=42)
dt_classifier.fit(X3_train, y3_train)
y3_pred = dt_classifier.predict(X3_test)

model_df['productivity_class'] = pd.qcut(model_df['2025 Annual'], q=3, labels=['Low', 'Medium', 'High'])

features_m4 = ['2018 Annual', '2019 Annual', '2020 Annual', '2021 Annual', '2022 Annual', '2023 Annual']
X4 = model_df[features_m4]
y4 = model_df['productivity_class']

X4_train, X4_test, y4_train, y4_test = train_test_split(X4, y4, test_size=0.25, random_state=42)

rf_classifier = RandomForestClassifier(n_estimators=100, random_state=42)
rf_classifier.fit(X4_train, y4_train)
y4_pred = rf_classifier.predict(X4_test)


classification.caption("Both classifiers use annual areas from 2018–2023. "
                       "Productivity classes are thirds of 2025 harvested area, not yield per hectare.")
classification.subheader("Classifier comparison")
classification.dataframe(pd.DataFrame([
    {"Model": "Decision Tree", "Target": "Crop type", "Accuracy": accuracy_score(y3_test, y3_pred)},
    {"Model": "Random Forest", "Target": "Productivity class", "Accuracy": accuracy_score(y4_test, y4_pred)},
]), hide_index=True)
crop_panel, area_panel = classification.tabs(["Decision Tree", "Random Forest"])
for panel, actual, predicted, names in [
    (crop_panel, y3_test, y3_pred, ["Corn", "Palay"]),
    (area_panel, y4_test, y4_pred, ["High", "Low", "Medium"]),
]:
    report = classification_report(actual, predicted, target_names=names, output_dict=True, zero_division=0)
    panel.dataframe(pd.DataFrame(report).T.drop(index="accuracy").round(3))

fig, axes = plt.subplots(1, 2, figsize=(16, 6))

cm3 = confusion_matrix(y3_test, y3_pred)
disp3 = ConfusionMatrixDisplay(confusion_matrix=cm3, display_labels=['Corn', 'Palay'])
disp3.plot(ax=axes[0], cmap='Blues', colorbar=False)
axes[0].set_title("Model 3: Crop Type Confusion Matrix")

y3_probs = dt_classifier.predict_proba(X3_test)[:, 1]
fpr3, tpr3, _ = roc_curve(y3_test, y3_probs)
roc_auc3 = auc(fpr3, tpr3)

axes[1].plot(fpr3, tpr3, color='darkorange', lw=2, label=f'ROC curve (AUC = {roc_auc3:.2f})')
axes[1].plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
axes[1].set_xlim([0.0, 1.0])
axes[1].set_ylim([0.0, 1.05])
axes[1].set_xlabel('False Positive Rate')
axes[1].set_ylabel('True Positive Rate')
axes[1].set_title('Model 3: Crop Type ROC Curve')
axes[1].legend(loc="lower right")

plt.tight_layout()
render(crop_panel)

fig, axes = plt.subplots(1, 2, figsize=(16, 6))
classes4 = ['High', 'Low', 'Medium']
cm4 = confusion_matrix(y4_test, y4_pred, labels=classes4)
disp4 = ConfusionMatrixDisplay(confusion_matrix=cm4, display_labels=classes4)
disp4.plot(ax=axes[0], cmap='Greens', colorbar=False)
axes[0].set_title("Model 4: Productivity Confusion Matrix")

y4_test_bin = label_binarize(y4_test, classes=classes4)
y4_probs = rf_classifier.predict_proba(X4_test)
n_classes = len(classes4)

for i in range(n_classes):
    fpr4, tpr4, _ = roc_curve(y4_test_bin[:, i], y4_probs[:, i])
    roc_auc4 = auc(fpr4, tpr4)
    axes[1].plot(fpr4, tpr4, lw=2, label=f'{classes4[i]} vs Rest (AUC = {roc_auc4:.2f})')

axes[1].plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
axes[1].set_xlim([0.0, 1.0])
axes[1].set_ylim([0.0, 1.05])
axes[1].set_xlabel('False Positive Rate')
axes[1].set_ylabel('True Positive Rate')
axes[1].set_title('Model 4: Productivity Multi-class ROC Curve')
axes[1].legend(loc="lower right")

plt.tight_layout()
render(area_panel)

regression.subheader("Regression model results")
regression.caption("The notebook uses a random 75/25 split of location and crop records. "
                   "Missing annual entries are set to zero before training and scoring.")
results = []
for name, years, target, actual, predicted in [
    ("Random Forest", "1987–2023", 2025, y1_test, y1_pred),
    ("Ridge", "1987–2025", 2026, y2_test, y2_pred),
]:
    results.append({
        "Model": name, "Input years": years, "Target year": str(target),
        "R²": round(r2_score(actual, predicted), 4),
        "RMSE (ha)": round(np.sqrt(mean_squared_error(actual, predicted)), 2),
    })
regression.dataframe(pd.DataFrame(results), hide_index=True)
if reported_2026.nunique() < 2:
    regression.warning("The 2026 annual column has no variation in reported data. "
                       "The Ridge scores reflect the notebook’s zero-filled target and do not establish forecast accuracy.")


def project(series, years, method):
    if method == "5-year average":
        return np.full(len(years), series.tail(5).mean())
    recent = series.tail(10)
    slope, intercept = np.polyfit(recent.index - recent.index[-1], recent.values, 1)
    return np.maximum(0, intercept + slope * (years - recent.index[-1]))


def forecast_crop(series, years):
    # Recreate the requested forecast horizons using only data available at each cutoff.
    horizons = years - series.index[-1]
    errors = {"5-year average": [], "10-year trend": []}
    for cutoff in series.index[9:]:
        targets = cutoff + horizons
        if not np.isin(targets, series.index).all():
            continue
        for method in errors:
            estimates = project(series.loc[:cutoff], targets, method)
            errors[method].append(np.abs(estimates - series.loc[targets].values))
    if not errors["5-year average"]:
        return None
    scores = {name: np.mean(values[-10:]) for name, values in errors.items()}
    best = min(scores, key=scores.get)
    return project(series, years, best), best, scores


def show_forecasts(panel, raw):
    panel.subheader("National harvested area · 2027–2030")
    panel.caption("Projections in hectares for the Philippines. Dashed lines show estimates beyond the last reported annual total.")
    years = np.arange(2027, 2031)
    national = raw.loc[raw["Geolocation"].str.strip().eq("PHILIPPINES")].set_index("Ecosystem/Croptype")
    table = pd.DataFrame({"Year": years.astype(str)})
    checks = []
    for crop, color, column in zip(["Palay", "Corn"], ["#13785D", "#B36312"], panel.columns(2)):
        if (national.index == crop).sum() != 1:
            column.warning(f"Expected one national total for {crop}.")
            continue
        series = national.loc[crop, [f"{y} Annual" for y in range(1987, 2027)]].astype(float)
        series.index = np.arange(1987, 2027)
        series = series[series > 0]
        result = forecast_crop(series, years) if len(series) >= 10 else None
        if result is None:
            column.warning(f"Insufficient annual data to evaluate forecasts for {crop}.")
            continue
        estimates, method, scores = result
        table[f"{crop} (ha)"] = estimates.round().astype(int)
        checks.append({"Crop": crop, "Selected method": method,
                       **{f"{key} MAE (ha)": round(value) for key, value in scores.items()}})
        last = series.index[-1]
        column.metric(f"{crop} · 2030 forecast", f"{estimates[-1]:,.0f} ha",
                      f"{estimates[-1] / series.iloc[-1] - 1:+.1%} vs {last}")
        column.caption(f"{method} based on national totals through {last}")
        fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
        recent = series.tail(15)
        ax.plot(recent.index, recent / 1e6, "o-", color=color, label="Reported", ms=4)
        ax.plot([last, *years], np.r_[recent.iloc[-1], estimates] / 1e6,
                "o--", color=color, markerfacecolor="white", label="Forecast")
        ax.axvspan(last, 2030, color=color, alpha=0.07)
        ax.set_ylabel("Million hectares")
        ax.set_xticks([*recent.index[:-1:4], last, 2027, 2030])
        ax.grid(axis="y", alpha=0.25)
        ax.legend(ncol=2, frameon=False)
        render(column)
    if checks:
        panel.subheader("Annual forecasts")
        panel.dataframe(table.style.format({col: "{:,.0f}" for col in table.columns[1:]}), hide_index=True)
        panel.subheader("Historical forecast errors")
        panel.caption("Each crop uses the method with the lower mean absolute error (MAE). "
                      "Tests use up to ten past cutoff years and the same lead times as the forecasts. "
                      "Only positive reported annual totals are used. Future weather and policy changes are not modeled.")
        panel.dataframe(pd.DataFrame(checks), hide_index=True)


def show_local_forecasts(panel, raw):
    panel.subheader("Harvested area by location")
    panel.caption("Choose a region or province directly. The workbook covers only part of the Philippines. "
                  "Regional totals come from the source, since some provinces are missing.")
    left, middle, right = panel.columns([1, 2, 1])
    level = left.radio("Geographic level", ["Region", "Province"], horizontal=True)
    names = raw["Geolocation"].str.strip()
    # The workbook uses two leading dots for regions and four for provinces.
    pattern = r"^\.\.[^.]" if level == "Region" else r"^\.{4}[^.]"
    rows = raw.loc[names.str.match(pattern, na=False)]
    places = sorted(rows["Geolocation"].unique())
    if not places:
        panel.info("No locations available for this level.")
        return
    place = middle.selectbox(level, places, format_func=lambda name: name.lstrip(". "))
    local = rows.loc[rows["Geolocation"] == place].set_index("Ecosystem/Croptype")
    crops = ["Palay", "Corn", "Irrigated Palay", "Rainfed Palay", "White Corn", "Yellow Corn"]
    crop = right.selectbox("Crop", [name for name in crops if name in local.index])
    if crop is None or (local.index == crop).sum() != 1:
        panel.warning("A unique crop record is required for forecasting.")
        return
    series = local.loc[crop, annual].astype(float)
    series.index = [int(col.split()[0]) for col in annual]
    series = series.dropna()
    if len(series) < 5 or series.index[-1] < 2025:
        panel.info("This selection needs at least five annual observations and recent data through 2025.")
        return

    years = np.arange(series.index[-1] + 1, 2031)
    # Use only observations preceding each test year, including for method selection.
    def predict(history, targets):
        result = forecast_crop(history, targets)
        if result is None:
            return project(history, targets, "5-year average"), "5-year average"
        return result[:2]

    future, method = predict(series, years)
    actual = series.iloc[5:].tail(10)
    past = pd.Series([predict(series.loc[:year - 1], np.array([year]))[0][0]
                      for year in actual.index], index=actual.index)
    first, second, third = panel.columns(3)
    first.metric(f"{series.index[-1]} actual", f"{series.iloc[-1]:,.1f} ha")
    second.metric(f"{years[0]} forecast", f"{future[0]:,.1f} ha")
    error = (actual - past).abs().mean()
    third.metric("Historical mean absolute error", f"{error:,.1f} ha" if len(past) else "Unavailable")
    panel.caption(f"Forecast method · {method}. Historical predictions use only earlier observations. "
                  "The model compares a recent average and a linear trend on past forecasts, "
                  "using the last five observations’ average when history is limited. Missing years are skipped.")
    chart, outlook = panel.columns([2, 1])
    chart.markdown(f"**Actual vs. predicted · {place.lstrip('. ')} · {crop}**")
    fig, ax = plt.subplots(figsize=(9, 4), layout="constrained")
    recent = series.tail(max(1, len(actual)))
    ax.plot(recent.index, recent, "o-", color="#13785D", label="Actual")
    if len(past):
        ax.plot(past.index, past, "s--", color="#B36312", label="Historical prediction")
    ax.axvspan(years[0] - 0.5, years[-1] + 0.4, color="#3164AA", alpha=0.08)
    ax.plot(years, future, "o--", color="#3164AA", label="Forecast")
    ax.set_xticks([*recent.index, *years])
    ax.tick_params(axis="x", labelrotation=45)
    ax.set_ylabel("Hectares")
    ax.yaxis.set_major_formatter("{x:,.0f}")
    ax.grid(axis="y", alpha=0.2)
    ax.legend(frameon=False, ncol=3, loc="lower left", bbox_to_anchor=(0, 1))
    render(chart)
    outlook.markdown("**Annual forecasts**")
    outlook.dataframe(pd.DataFrame({"Year": years.astype(str), "Forecast (ha)": future.round(2)}),
                      hide_index=True)
    if len(past):
        with panel.expander("Historical predictions and errors"):
            st.dataframe(pd.DataFrame({"Year": actual.index.astype(str), "Actual (ha)": actual,
                                       "Predicted (ha)": past, "Absolute error (ha)": (actual - past).abs()}
                                      ).round(2), hide_index=True)


show_local_forecasts(forecasting, df)
forecasting.divider()
show_forecasts(forecasting, df)
