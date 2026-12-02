#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="CO2 Emissions Dashboard", page_icon="🌱", layout="wide")

# --- Data ingestion ---
@st.cache_data
def load_data():
    # Expected repository structure:
    # repo/
    #   data/co2_emissions.csv
    #   week10/lecture10_app.py
    data_path = Path("/content/co2_emissions.csv")
    df = pd.read_csv(data_path)
    df["Date"] = pd.to_datetime(df["Year"].astype(str) + "-01-01")
    return df

df = load_data()

# --- Page title ---
st.title("🌱 CO₂ Emissions Explorer")
st.caption("Source: [Our World in Data — CO₂ emissions](https://ourworldindata.org/co2-emissions)")

# --- Sidebar filters ---
with st.sidebar:
    st.header("Filters")

    regions = ["All regions"] + sorted(df["Region"].dropna().unique().tolist())
    selected_region = st.selectbox("Region", options=regions)

    if selected_region == "All regions":
        country_options = sorted(df["Country"].dropna().unique().tolist())
    else:
        country_options = sorted(
            df.loc[df["Region"] == selected_region, "Country"].dropna().unique().tolist()
        )

    default_countries = country_options[:3]
    selected_countries = st.multiselect(
        "Countries", options=country_options, default=default_countries
    )

    year_min = int(df["Year"].min())
    year_max = int(df["Year"].max())
    default_range = (max(year_min, 2000), min(year_max, 2022))
    year_range = st.slider(
        "Year range",
        min_value=year_min,
        max_value=year_max,
        value=default_range,
    )

    st.divider()
    metric = st.radio("Metric", ["Total CO2 (Mt)", "CO2 per capita"])

# --- Filter data and handle empty selections ---
if not selected_countries:
    st.warning("Select at least one country.")
    st.stop()

filtered = df[
    df["Country"].isin(selected_countries)
    & df["Year"].between(year_range[0], year_range[1])
].copy()

if filtered.empty:
    st.warning("No data is available for these filters. Please change your selection.")
    st.stop()

y_col = "CO2_Mt" if metric == "Total CO2 (Mt)" else "CO2_per_capita"
y_label = "CO2 Emissions (Mt)" if y_col == "CO2_Mt" else "CO2 per Capita"

st.caption(
    f"{len(selected_countries)} countries | {selected_region} | "
    f"{year_range[0]}–{year_range[1]} | {metric}"
)

# --- KPI calculations (based on total CO2 emissions) ---
first_year = int(filtered["Year"].min())
last_year = int(filtered["Year"].max())

first_year_total = filtered.loc[filtered["Year"] == first_year, "CO2_Mt"].sum()
last_year_data = filtered[filtered["Year"] == last_year]
last_year_total = last_year_data["CO2_Mt"].sum()

if first_year_total != 0:
    percent_change = ((last_year_total - first_year_total) / first_year_total) * 100
else:
    percent_change = None

top_country_row = last_year_data.loc[last_year_data["CO2_Mt"].idxmax()]
top_country = top_country_row["Country"]
top_country_value = top_country_row["CO2_Mt"]

st.subheader("Key indicators")
kpi1, kpi2, kpi3 = st.columns(3)
kpi1.metric(
    f"Total CO₂ in {last_year}",
    f"{last_year_total:,.2f} Mt",
)
kpi2.metric(
    f"Change: {first_year} to {last_year}",
    "N/A" if percent_change is None else f"{percent_change:+.2f}%",
    help="Percentage change in combined emissions across the selected countries.",
)
kpi3.metric(
    "Highest-emitting country",
    str(top_country),
    f"{top_country_value:,.2f} Mt in {last_year}",
)

# --- Charts ---
col1, col2 = st.columns(2)

with col1:
    fig1 = px.line(
        filtered,
        x="Year",
        y=y_col,
        color="Country",
        labels={y_col: y_label},
        title=f"{metric} over time",
        template="plotly_white",
        hover_name="Country",
        hover_data={"Country": False},
        color_discrete_sequence=px.colors.qualitative.Safe,
    )
    fig1.update_layout(font=dict(family="Arial"), xaxis=dict(title=""))
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    latest = (
        filtered[filtered["Year"] == last_year]
        .sort_values(y_col, ascending=True)
    )
    fig2 = px.bar(
        latest,
        x=y_col,
        y="Country",
        orientation="h",
        color_discrete_sequence=["#2E75B6"],
        labels={y_col: y_label},
        title=f"{last_year} ranking",
        template="plotly_white",
    )
    max_value = latest[y_col].max()
    fig2.update_layout(
        font=dict(family="Arial"),
        xaxis=dict(range=[0, max_value * 1.15 if pd.notna(max_value) and max_value > 0 else 1]),
    )
    fig2.update_traces(marker_line_width=0)
    st.plotly_chart(fig2, use_container_width=True)
