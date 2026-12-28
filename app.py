# streamlit app - aqi / heat map of rajasthan districts
# run: streamlit run app.py
import pandas as pd
import pydeck as pdk
import streamlit as st

st.set_page_config(page_title="Rajasthan Air & Heat Watch", layout="wide")


@st.cache_data(ttl=3600)
def load():
    df = pd.read_csv("data/gold/gold_daily.csv", parse_dates=["day"])
    loc = pd.read_csv("config/districts.csv")
    return df.merge(loc, on="district")


df = load()

# cpcb colours
aqi_colors = {
    "Good": [0, 176, 80],
    "Satisfactory": [146, 208, 80],
    "Moderate": [255, 230, 0],
    "Poor": [255, 140, 0],
    "Very Poor": [230, 0, 0],
    "Severe": [130, 0, 30],
}
heat_colors = {
    "Cold": [70, 130, 220],
    "Normal": [150, 150, 150],
    "Hot": [255, 170, 0],
    "Heatwave": [235, 70, 0],
    "Severe heatwave": [150, 0, 0],
}

st.title("Rajasthan Air & Heat Watch")
st.caption("India AQI (CPCB) and heat level for all 33 districts. data updates daily at 7am IST via github actions")

days = sorted(df["day"].dt.date.unique())
c1, c2 = st.columns([1, 1])
day = c1.date_input("Date", value=days[-1], min_value=days[0], max_value=days[-1])
view = c2.radio("Show", ["Air quality", "Heat"], horizontal=True)

today = df[df["day"].dt.date == day].copy()
if today.empty:
    st.warning("no data for this date")
    st.stop()

if view == "Air quality":
    today["color"] = today["aqi_category"].map(aqi_colors)
    today["label"] = today["aqi_category"]
    today["radius"] = 8000 + today["india_aqi"] * 60
else:
    today["color"] = today["heat_level"].map(heat_colors)
    today["label"] = today["heat_level"]
    today["radius"] = 8000 + today["temp_max_c"].clip(lower=0) * 300

# small cards on top
worst = today.sort_values("india_aqi", ascending=False).iloc[0]
hottest = today.sort_values("temp_max_c", ascending=False).iloc[0]
m1, m2, m3 = st.columns(3)
m1.metric("Worst air", worst["district"], f"AQI {int(worst['india_aqi'])} ({worst['aqi_category']})", delta_color="off")
m2.metric("Hottest", hottest["district"], f"{hottest['temp_max_c']} °C", delta_color="off")
bad = (today["aqi_category"].isin(["Poor", "Very Poor", "Severe"])).sum()
m3.metric("Districts with Poor+ air", f"{bad} / {len(today)}")

layer = pdk.Layer(
    "ScatterplotLayer",
    data=today,
    get_position=["longitude", "latitude"],
    get_fill_color="color",
    get_radius="radius",
    opacity=0.75,
    pickable=True,
)
tooltip = {"text": "{district}\nAQI: {india_aqi} ({aqi_category})\nMax temp: {temp_max_c} °C\n{heat_level}"}
st.pydeck_chart(
    pdk.Deck(
        layers=[layer],
        initial_view_state=pdk.ViewState(latitude=26.8, longitude=73.8, zoom=5.6),
        tooltip=tooltip,
        map_style=None,
    ),
    height=520,
)

legend = aqi_colors if view == "Air quality" else heat_colors
st.markdown(" ".join(
    f"<span style='background:rgb({c[0]},{c[1]},{c[2]});padding:2px 8px;border-radius:4px;margin-right:6px;color:white'>{k}</span>"
    for k, c in legend.items()), unsafe_allow_html=True)

left, right = st.columns(2)
with left:
    st.subheader("All districts")
    show = today[["district", "india_aqi", "aqi_category", "temp_max_c", "heat_level"]]
    st.dataframe(show.sort_values("india_aqi", ascending=False), hide_index=True, width="stretch")
with right:
    st.subheader("Trend")
    d = st.selectbox("District", sorted(df["district"].unique()))
    last = df[(df["district"] == d) & (df["day"].dt.date <= day)].tail(90).set_index("day")
    st.line_chart(last[["india_aqi"]] if view == "Air quality" else last[["temp_max_c"]])
