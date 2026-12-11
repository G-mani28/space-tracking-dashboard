
import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go
import numpy as np

from datetime import datetime, timezone

st.set_page_config(
    page_title="Live Space Tracker",
    page_icon="🛰️",
    layout="wide"
)

st.title("🛰️ SPACE SURVEILLANCE DASHBOARD")
st.caption("ISS Orbital Tracking | Alternative ISS API | Python")

@st.cache_data(ttl=60, show_spinner=False)
def download_iss_data():

    url = "https://api.wheretheiss.at/v1/satellites/25544"

    response = requests.get(
        url,
        params={"units": "kilometers"},
        timeout=15
    )

    response.raise_for_status()

    data = response.json()

    required_fields = [
        "latitude",
        "longitude",
        "altitude",
        "velocity"
    ]

    for field in required_fields:
        if field not in data:
            raise ValueError(f"Missing API field: {field}")

    return data


def calculate_iss_position(record):

    latitude = float(record["latitude"])
    longitude = float(record["longitude"])
    altitude = float(record["altitude"])

    # API velocity is in km/hour.
    velocity = float(record["velocity"]) / 3600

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

    with st.spinner("Fetching ISS position..."):

        record = download_iss_data()

    # Save the last successful reading
    st.session_state["last_iss_record"] = record

    data_is_current = True

except Exception as error:

    if "last_iss_record" in st.session_state:

        record = st.session_state["last_iss_record"]

        data_is_current = False

        st.warning(
            "Unable to fetch new ISS data. "
            "Showing the last successful reading."
        )

    else:

        st.error("Unable to connect to the ISS data service.")

        st.write("Connection details:", str(error))

        st.info(
            "Please try again later. "
            "The dashboard cannot show live data until "
            "the API becomes available."
        )

        st.stop()

iss = calculate_iss_position(record)

if data_is_current:
    st.success("ISS position data loaded successfully!")
else:
    st.warning("Displayed position is not the latest reading.")

st.subheader("🌍 International Space Station")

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
    f"{iss['velocity']:.3f} km/s"
)

st.subheader("🛰️ ISS 3D Earth Tracking")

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

st.subheader("📡 ISS Information")

timestamp = record.get("timestamp")

if timestamp is not None:
    epoch = datetime.fromtimestamp(
        float(timestamp),
        tz=timezone.utc
    ).strftime("%Y-%m-%d %H:%M:%S UTC")
else:
    epoch = "Unknown"

orbital_info = pd.DataFrame({
    "Parameter": [
        "Satellite",
        "NORAD Catalog ID",
        "Data Source",
        "Position Timestamp",
        "Visibility"
    ],
    "Value": [
        "International Space Station",
        "25544",
        "Where the ISS at? API",
        epoch,
        record.get("visibility", "Unknown")
    ]
})

st.dataframe(
    orbital_info,
    use_container_width=True,
    hide_index=True
)

st.caption(
    "ISS position is obtained from an external API. "
    "Velocity is converted from km/h to km/s. "
    "3D coordinates are calculated using latitude, "
    "longitude and altitude. This is not direct telemetry."
)

st.markdown(
    "[ISS API documentation](https://docs.wheretheiss.at/w/developer)"
)

if st.button("🔄 Refresh ISS Position"):

    download_iss_data.clear()

    st.rerun()
