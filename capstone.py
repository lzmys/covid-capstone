import streamlit as st
import pandas as pd
import plotly.express as px

# -----------------------------
# Page setup
# -----------------------------
st.set_page_config(
    page_title="COVID-19 Country Dashboard",
    layout="wide"
)

st.title("COVID-19 Country Dashboard")
st.write(
    "This app displays daily or cumulative COVID-19 confirmed case counts "
    "for user-selected countries using Johns Hopkins CSSE COVID-19 time series data."
)

# -----------------------------
# Load data
# -----------------------------
@st.cache_data
def load_data():
    url = "https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_confirmed_global.csv"
    data = pd.read_csv(url)
    return data

data = load_data()

# -----------------------------
# Clean data
# -----------------------------
# Drop geographic columns that are not needed for the country-level trend
date_columns = data.columns[4:]

# Group by country because some countries have multiple provinces/regions
country_data = data.groupby("Country/Region")[date_columns].sum()

# Convert wide data to long data
long_data = country_data.reset_index().melt(
    id_vars="Country/Region",
    var_name="Date",
    value_name="Cumulative Cases"
)

# Convert Date column to datetime format
long_data["Date"] = pd.to_datetime(long_data["Date"])

# Sort data before calculating daily cases
long_data = long_data.sort_values(["Country/Region", "Date"])

# Calculate daily cases from cumulative cases
long_data["Daily Cases"] = long_data.groupby("Country/Region")["Cumulative Cases"].diff()

# Replace missing first-day daily cases with cumulative value
long_data["Daily Cases"] = long_data["Daily Cases"].fillna(long_data["Cumulative Cases"])

# Some datasets may have negative corrections; set them to 0 for easier interpretation
long_data["Daily Cases"] = long_data["Daily Cases"].clip(lower=0)

# -----------------------------
# Sidebar controls
# -----------------------------
st.sidebar.header("User Options")

countries = sorted(long_data["Country/Region"].unique())

selected_countries = st.sidebar.multiselect(
    "Select countries:",
    options=countries,
    default=["US", "China", "Japan"]
)

case_type = st.sidebar.radio(
    "Select case count type:",
    options=["Daily Cases", "Cumulative Cases"]
)

# Select date range
min_date = long_data["Date"].min()
max_date = long_data["Date"].max()

date_range = st.sidebar.date_input(
    "Select date range:",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)
# -----------------------------
# Filter data
# -----------------------------
filtered_data = long_data[
    long_data["Country/Region"].isin(selected_countries)
]

if len(date_range) == 2:
    start_date, end_date = date_range
    filtered_data = filtered_data[
        (filtered_data["Date"] >= pd.to_datetime(start_date)) &
        (filtered_data["Date"] <= pd.to_datetime(end_date))
    ]

# -----------------------------
# Display chart
# -----------------------------
st.subheader(f"{case_type} Over Time")
# -----------------------------
# Summary statistics
# -----------------------------
if len(selected_countries) > 0:

    total_cases = int(filtered_data["Cumulative Cases"].max())

    peak_daily = int(filtered_data["Daily Cases"].max())

    latest_daily = int(
        filtered_data.sort_values("Date")["Daily Cases"].iloc[-1]
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Cases", f"{total_cases:,}")

    col2.metric("Peak Daily Cases", f"{peak_daily:,}")

    col3.metric("Latest Daily Cases", f"{latest_daily:,}")

if len(selected_countries) == 0:
    st.warning("Please select at least one country.")
else:
    fig = px.line(
        filtered_data,
        x="Date",
        y=case_type,
        color="Country/Region",
        title=f"{case_type} by Country",
        labels={
            "Date": "Date",
            case_type: case_type,
            "Country/Region": "Country"
        }
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Data Preview")
    st.dataframe(filtered_data.head(20))

# -----------------------------
# App explanation
# -----------------------------
st.markdown("---")
st.write(
    "Data source: Johns Hopkins University Center for Systems Science and Engineering "
    "COVID-19 time series dataset."
)