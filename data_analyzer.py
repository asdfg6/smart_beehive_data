import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from main import process_and_merge_beehive_files

# PAGE CONFIG

st.set_page_config(
    page_title="Beehive Monitor",
    layout="wide"
)

# Hide Streamlit default UI and clean margins
hide_streamlit_style = """
<style>
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}
.block-container {
    padding-top: 1rem;
    padding-bottom: 1rem;
    padding-left: 2rem;
    padding-right: 2rem;
}
html, body, [class*="css"] {
    font-size: 14px;
}
h1, h2, h3 {
    font-weight: 500;
}
</style>
"""
st.markdown(hide_streamlit_style, unsafe_allow_html=True)

# -------------------------------------------------
# FILE PAIR CONFIGURATIONS
# -------------------------------------------------
# We now group matching timelines into a single choice block
file_pairs = {
    "11:27 Run": {
        "sync": r"C:\Users\kkuis\Desktop\Vaihto\IndustrialProject\BeehiveData\Data\IRP26_Beehive_24_04_2026_11_27_07_Sync.txt",
        "async": r"C:\Users\kkuis\Desktop\Vaihto\IndustrialProject\BeehiveData\Data\IRP26_Beehive_24_04_2026_11_27_07_Async.txt"
    },
    "11:38 Run": {
        "sync": r"C:\Users\kkuis\Desktop\Vaihto\IndustrialProject\BeehiveData\Data\IRP26_Beehive_24_04_2026_11_38_17_Sync.txt",
        "async": r"C:\Users\kkuis\Desktop\Vaihto\IndustrialProject\BeehiveData\Data\IRP26_Beehive_24_04_2026_11_38_17_Async.txt"
    }
}

# -------------------------------------------------
# SIDEBAR
# -------------------------------------------------
st.sidebar.title("Beehive Data Settings")

selected_label = st.sidebar.selectbox(
    "Select Measurement Window",
    list(file_pairs.keys()),
    index=0
)

target_sync = file_pairs[selected_label]["sync"]
target_async = file_pairs[selected_label]["async"]

# -------------------------------------------------
# LOAD & MERGE DATA
# -------------------------------------------------
df_clean, sensor_cols = process_and_merge_beehive_files(target_sync, target_async)

# -------------------------------------------------
# MAIN VIEW DISPLAY
# -------------------------------------------------
if df_clean is not None:

    st.title("Beehive Combined Monitoring Dashboard")
    st.caption(f"Showing combined data stream for: **{selected_label}**")

    # Quick KPI summary metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(label="High-Freq Data Points (Sync Base)", value=f"{len(df_clean):,}")
    with col2:
        st.metric(label="Total Tracked Indicators", value=len(sensor_cols))

    st.divider()

    # SENSOR VISUALIZATIONS

    st.subheader("Sensor Timeline Visualizations")

    # Downsample high-frequency data for smooth plotting performance
    MAX_POINTS = 4000
    if len(df_clean) > MAX_POINTS:
        step = len(df_clean) // MAX_POINTS
        plot_df = df_clean.iloc[::step].copy()
    else:
        plot_df = df_clean.copy()

    for sensor in sensor_cols:
        fig, ax = plt.subplots(figsize=(12, 2.5))

        # Give distinct line colors to environment vs audio/vibrations if wanted
        line_color = "darkorange" if "humidity" in sensor.lower() or "temp" in sensor.lower() else "black"

        ax.plot(
            plot_df["Time"],
            plot_df[sensor],
            linewidth=0.8,
            color=line_color
        )

        ax.set_title(sensor, fontsize=10, loc="left")
        ax.grid(True, alpha=0.2)
        ax.set_xlabel("")
        ax.set_ylabel("")
        plt.xticks(rotation=10)

        st.pyplot(fig)
        plt.close(fig)

    # ---------------------------------------------
    # STATISTICAL METRICS TABLE
    # ---------------------------------------------
    st.divider()
    st.subheader("Sensor Statistical Summary")
    st.dataframe(
        df_clean[sensor_cols].describe().round(4),
        use_container_width=True
    )

else:
    st.error(f"Failed to process or align datasets. Context: {sensor_cols}")