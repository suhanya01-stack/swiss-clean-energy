import json
import pandas as pd
import plotly.express as px
import streamlit as st

# 1. Page Setup
st.set_page_config(page_title="Swiss Clean Energy", page_icon="⚡", layout="wide")



# Title with Green Gradient Background (no link symbol)
st.markdown("""
    <div style="background: linear-gradient(90deg, #065F46, #10B981); padding: 15px 25px; border-radius: 10px; margin-bottom: 15px;">
        <h1 style="color: white; margin: 0; font-size: 40px;">⚡ Clean Energy Sources in Switzerland</h1>
    </div>
""", unsafe_allow_html=True)


# 2. Load CSV & GeoJSON
@st.cache_data
def load_data():
    df = pd.read_csv("renewable_power_plants_CH.csv")
    with open("georef-switzerland-kanton.geojson", "r", encoding="utf-8") as f:
        swiss_geojson = json.load(f)
    return df, swiss_geojson

df, swiss_geojson = load_data()

# Match 2-letter codes (ZH) to full names (Zürich)
canton_names = {
    "ZH": "Zürich", "BE": "Bern", "LU": "Luzern", "UR": "Uri",
    "SZ": "Schwyz", "OW": "Obwalden", "NW": "Nidwalden", "GL": "Glarus",
    "ZG": "Zug", "FR": "Fribourg", "SO": "Solothurn", "BS": "Basel-Stadt",
    "BL": "Basel-Landschaft", "SH": "Schaffhausen", "AR": "Appenzell Ausserrhoden",
    "AI": "Appenzell Innerrhoden", "SG": "St. Gallen", "GR": "Graubünden",
    "AG": "Aargau", "TG": "Thurgau", "TI": "Ticino", "VD": "Vaud",
    "VS": "Valais", "NE": "Neuchâtel", "GE": "Genève", "JU": "Jura"
}
df["canton_name"] = df["canton"].map(canton_names)
df["year"] = pd.to_datetime(df["commissioning_date"], errors="coerce").dt.year

# Colors & Clean Labels
ENERGY_COLORS = {
    "Hydro": "#2563EB",
    "Solar": "#F59E0B",
    "Wind": "#10B981",
    "Bioenergy": "#8B5CF6"
}

CLEAN_LABELS = {
    "electrical_capacity": "Capacity (MW)",
    "canton_name": "Canton",
    "energy_source_level_2": "Energy Source",
    "cumulative": "Cumulative (MW)",
    "year": "Year"
}

# 3. Left Sidebar Dropdowns
st.sidebar.header("🎛️ Filters", anchor=False)

canton_list = ["All Cantons"] + sorted(df["canton_name"].dropna().unique())
selected_canton = st.sidebar.selectbox("Select Canton:", canton_list)

source_list = ["All Sources", "Hydro", "Solar", "Wind", "Bioenergy"]
selected_source = st.sidebar.selectbox("Select Energy Source:", source_list)

# Filter Data
filtered_df = df.copy()
if selected_canton != "All Cantons":
    filtered_df = filtered_df[filtered_df["canton_name"] == selected_canton]
if selected_source != "All Sources":
    filtered_df = filtered_df[filtered_df["energy_source_level_2"] == selected_source]

# 4. Top Summary Numbers
col1, col2, col3 = st.columns(3)
col1.metric("Total Capacity (MW)", f"{filtered_df['electrical_capacity'].sum():,.0f}")
col2.metric("Total Power Plants", f"{len(filtered_df):,}")
col3.metric("Selected Canton", selected_canton)

st.divider()

# 5. Row 1: Map & Bar Chart
left, right = st.columns(2)

with left:
    # Automatic Light / Dark map style
    map_theme = "carto-darkmatter" if st.context.theme.type == "dark" else "carto-positron"

    canton_sum = filtered_df.groupby("canton_name", as_index=False)["electrical_capacity"].sum()
    fig_map = px.choropleth_map(
        canton_sum,
        geojson=swiss_geojson,
        locations="canton_name",
        featureidkey="properties.kan_name",
        color="electrical_capacity",
        color_continuous_scale="Emrld",
        map_style=map_theme,
        center={"lat": 46.8182, "lon": 8.2275},
        zoom=6.2,
        labels=CLEAN_LABELS,
        title="Capacity by Canton (MW)",
        height=320
    )
    fig_map.update_layout(margin={"r":0,"t":35,"l":0,"b":0})
    st.plotly_chart(fig_map, use_container_width=True)

with right:
    canton_mix = filtered_df.groupby(["canton_name", "energy_source_level_2"], as_index=False)["electrical_capacity"].sum()
    fig_bar = px.bar(
        canton_mix,
        x="canton_name",
        y="electrical_capacity",
        color="energy_source_level_2",
        color_discrete_map=ENERGY_COLORS,
        labels=CLEAN_LABELS,
        title="Energy Mix by Canton",
        height=320
    )
    fig_bar.update_layout(
        xaxis={"categoryorder": "total descending", "tickangle": 45},
        margin={"r":0,"t":35,"l":0,"b":0}
    )
    st.plotly_chart(fig_bar, use_container_width=True)

# 6. Row 2: Line Chart & Treemap
left2, right2 = st.columns(2)

with left2:
    yearly = filtered_df.groupby(["year", "energy_source_level_2"], as_index=False)["electrical_capacity"].sum()
    yearly = yearly.sort_values("year")
    yearly["cumulative"] = yearly.groupby("energy_source_level_2")["electrical_capacity"].cumsum()
    yearly_1980 = yearly[yearly["year"] >= 1980]

    if not yearly_1980.empty:
        fig_line = px.line(
            yearly_1980,
            x="year",
            y="cumulative",
            color="energy_source_level_2",
            color_discrete_map=ENERGY_COLORS,
            labels=CLEAN_LABELS,
            title="Growth Over Time (MW)",
            height=320
        )
        fig_line.update_layout(margin={"r":0,"t":35,"l":0,"b":0})
        st.plotly_chart(fig_line, use_container_width=True)
    else:
        st.info("No data available from 1980 onward for this selection.")

with right2:
    clean_df = filtered_df.dropna(subset=["canton_name", "energy_source_level_2", "electrical_capacity"])
    
    # Group by Canton & Energy Source so every box shows total MW & plant count
    tree_df = (
        clean_df.groupby(["canton_name", "energy_source_level_2"], as_index=False)
        .agg(
            electrical_capacity=("electrical_capacity", "sum"),
            plant_count=("electrical_capacity", "count")
        )
    )

    fig_tree = px.treemap(
        tree_df,
        path=[px.Constant("Switzerland"), "canton_name", "energy_source_level_2"],
        values="electrical_capacity",
        color="energy_source_level_2",
        color_discrete_map=ENERGY_COLORS,
        hover_data={"electrical_capacity": ":,.1f", "plant_count": ":,"},
        labels={
            "electrical_capacity": "Capacity (MW)",
            "plant_count": "Power Plants",
            "energy_source_level_2": "Energy Source",
            "canton_name": "Canton"
        },
        title="Switzerland Energy Hierarchy (MW & Share)",
        height=320
    )

    # Show Label + MW Value + % Share inside the boxes
    fig_tree.update_traces(
        textinfo="label+value+percent parent",
        texttemplate="<b>%{label}</b><br>%{value:,.0f} MW (%{percentParent:.1%})",
        hovertemplate="<b>%{label}</b><br>Capacity: %{value:,.1f} MW<br>Share of Parent: %{percentParent:.1%}<extra></extra>"
    )
    fig_tree.update_layout(margin={"r": 0, "t": 40, "l": 0, "b": 0})
    st.plotly_chart(fig_tree, use_container_width=True)
