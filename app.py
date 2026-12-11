

import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
import numpy as np

from io import StringIO
from skyfield.api import EarthSatellite, load
st.set_page_config(
    page_title="Live Space Tracker",
    page_icon="🛰️",
    layout="wide"
)

st.title("🛰️ SPACE SURVEILLANCE DASHBOARD")
st.caption("ISS Orbital Tracking | CelesTrak | Python")

@st.cache_data(ttl=7200)
def download_iss_data():

    url = (
        "https://celestrak.org/NORAD/elements/gp.php"
        "?CATNR=25544&FORMAT=CSV"
    )

    response = requests.get(url, timeout=30)

    if response.status_code != 200:
        raise RuntimeError(
            f"CelesTrak returned HTTP {response.status_code}. "
        )

    if not response.text.strip():
        raise RuntimeError("CelesTrak returned empty data.")

    data = pd.read_csv(StringIO(response.text))

    if data.empty:
        raise RuntimeError("No ISS orbital records found.")

    return data.iloc[0].to_dict()

def calculate_iss_position(record):

    ts = load.timescale()

    satellite = EarthSatellite.from_omm(
        ts,
        record
    )

    now = ts.now()

    position = satellite.at(now)

    subpoint = position.subpoint()

    latitude = subpoint.latitude.degrees
    longitude = subpoint.longitude.degrees
    altitude = subpoint.elevation.km

    velocity = np.linalg.norm(
        position.velocity.km_per_s
    )
    radius = 6371.0 + altitude

    lat_rad = np.radians(latitude)
    lon_rad = np.radians(longitude)

    x = radius * np.cos(lat_rad) * np.cos(lon_rad)
    y = radius * np.cos(lat_rad) * np.sin(lon_rad)
    z = radius * np.sin(lat_rad)

    return {
        "latitude": latitude,
        "longitude": longitude,
        "altitude": altitude,
        "velocity": velocity,
        "x": x,
        "y": y,
        "z": z
    }

def create_earth():

    u = np.linspace(0, 2 * np.pi, 60)
    v = np.linspace(0, np.pi, 40)

    x = 6371 * np.outer(
        np.cos(u),
        np.sin(v)
    )

    y = 6371 * np.outer(
        np.sin(u),
        np.sin(v)
    )

    z = 6371 * np.outer(
        np.ones_like(u),
        np.cos(v)
    )

    fig = go.Figure()

    fig.add_trace(go.Surface(
        x=x,
        y=y,
        z=z,
        colorscale="Earth",
        showscale=False,
        opacity=0.9,
        name="Earth"
    ))

    return fig


try:

    with st.spinner("Downloading ISS orbital data..."):

        record = download_iss_data()

        iss = calculate_iss_position(record)

    st.success("ISS orbital data loaded successfully!")

    st.subheader("International Space Station")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Latitude",
        f"{iss['latitude']:.2f}°"
    )

    col2.metric(
        "Longitude",
        f"{iss['longitude']:.2f}°"
    )

    col3.metric(
        "Altitude",
        f"{iss['altitude']:.2f} km"
    )

    col4.metric(
        "Velocity",
        f"{iss['velocity']:.2f} km/s"
    )
    st.subheader("🌍 ISS 3D Earth Tracking")

    fig = create_earth()

    fig.add_trace(go.Scatter3d(
        x=[iss["x"]],
        y=[iss["y"]],
        z=[iss["z"]],
        mode="markers+text",
        name="ISS",
        text=["ISS"],
        textposition="top center",
        marker=dict(
            size=7,
            color="red"
        )
    ))

    fig.update_layout(
        height=650,
        paper_bgcolor="#07111f",
        font=dict(color="white"),
        scene=dict(
            bgcolor="#07111f",
            aspectmode="data",
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            zaxis=dict(visible=False)
        ),
        margin=dict(l=0, r=0, t=20, b=0)
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("📡 Orbital Information")

    orbital_info = pd.DataFrame({
        "Parameter": [
            "Satellite",
            "NORAD Catalog ID",
            "International Designator",
            "Orbital Data Epoch"
        ],
        "Value": [
            record.get("OBJECT_NAME", "ISS"),
            record.get("NORAD_CAT_ID", "25544"),
            record.get("OBJECT_ID", "1998-067A"),
            record.get("EPOCH", "Unknown")
        ]
    })

    st.dataframe(
        orbital_info,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Positions are calculated from orbital elements, "
        "not direct satellite telemetry."
    )

except Exception as error:

    st.error(f"Dashboard error: {error}")

    st.info(
        "Check your internet connection and try again later. "
        "Avoid repeatedly requesting data from CelesTrak."
    )
