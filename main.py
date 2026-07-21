import os
import pandas as pd
from png_generate import (
    save_combined_plots,
    save_health_index_plot
)
from health_index import calculate_health_index


def process_sync_file(file_path, max_rows=100000):
    """Reads ONLY the sync file format."""

    if not os.path.exists(file_path):
        return None, f"Error: File not found at {file_path}"

    header_line_idx = None

    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        for idx, line in enumerate(f):
            if "Time [-]" in line:
                header_line_idx = idx
                break

    if header_line_idx is None:
        return None, "Could not locate header."

    df = pd.read_csv(
        file_path,
        sep=';',
        skiprows=header_line_idx,
        low_memory=True
    )

    if len(df) > max_rows:
        step = max(1, len(df) // max_rows)
        df = df.iloc[::step].copy()

    df.columns = ["Time"] + [
        c.split("/", 1)[1].strip() if "/" in c else c.strip()
        for c in df.columns[1:]
    ]

    df["Time"] = (
        df["Time"]
        .astype(str)
        .str.replace(",", ".", regex=False)
    )

    df["Time"] = pd.to_datetime(
        df["Time"],
        format="%d.%m.%Y %H:%M:%S.%f",
        errors="coerce"
    )

    sensor_cols = [c for c in df.columns if c != "Time"]

    for c in sensor_cols:
        df[c] = (
            df[c]
            .astype(str)
            .str.replace(",", ".", regex=False)
        )
        df[c] = pd.to_numeric(df[c], errors="coerce")

    df = df.dropna(subset=["Time"] + sensor_cols)
    df = df[(df[sensor_cols] != 0).any(axis=1)]

    return df, sensor_cols


def process_async_file(file_path):
    #Reads the async file (humidity, pressure, temperature).

    if not os.path.exists(file_path):
        return None, f"Error: File not found at {file_path}"

    header_line_idx = None

    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        for idx, line in enumerate(f):
            if "Time [-]" in line:
                header_line_idx = idx
                break

    if header_line_idx is None:
        return None, "Could not locate header."

    df = pd.read_csv(
        file_path,
        sep=';',
        skiprows=header_line_idx,
        low_memory=True
    )

    df.columns = ["Time"] + [
        c.split("/", 1)[1].strip() if "/" in c else c.strip()
        for c in df.columns[1:]
    ]

    df["Time"] = (
        df["Time"]
        .astype(str)
        .str.replace(",", ".", regex=False)
    )

    df["Time"] = pd.to_datetime(
        df["Time"],
        format="%d.%m.%Y %H:%M:%S.%f",
        errors="coerce"
    )

    sensor_cols = [c for c in df.columns if c != "Time"]

    for c in sensor_cols:
        df[c] = (
            df[c]
            .astype(str)
            .str.replace(",", ".", regex=False)
        )
        df[c] = pd.to_numeric(df[c], errors="coerce")

    df = df.dropna(subset=["Time"])

    return df, sensor_cols


def remove_startup_spikes(df, sensor_cols, threshold=2.0):
    start_idx = 0

    for sensor in sensor_cols:
        sensor_lower = sensor.lower()

        if any(k in sensor_lower for k in ["temp", "humidity", "pressure"]):
            diffs = df[sensor].diff().abs()
            stable_points = diffs < threshold

            if stable_points.any():
                first_stable = stable_points.idxmax()
                if first_stable > start_idx:
                    start_idx = first_stable

    return df.iloc[start_idx:].copy()


def process_sync_and_async(sync_path, async_path):
    #Loads both files and merges them.

    df_sync, sync_sensors = process_sync_file(sync_path)
    df_async, async_sensors = process_async_file(async_path)

    if df_sync is None:
        return None, f"Sync Error: {sync_sensors}"
    if df_async is None:
        return None, f"Async Error: {async_sensors}"

    df_sync = df_sync.sort_values("Time")
    df_async = df_async.sort_values("Time")

    # Merge async onto sync timestamps
    df_merged = pd.merge_asof(
        df_sync,
        df_async,
        on="Time",
        direction="backward",
        tolerance=pd.Timedelta(milliseconds=500)
    )

    # Forward-fill async sensors (they update at ~8Hz, sync at 20kHz)
    df_merged[async_sensors] = df_merged[async_sensors].ffill(limit=10000)

    all_sensors = sync_sensors + async_sensors

    df_merged = remove_startup_spikes(df_merged, all_sensors)
    df_merged = df_merged[df_merged["Time"] >= df_merged["Time"].min() + pd.Timedelta(seconds=2)]

    # Downsample
    row_count = len(df_merged)

    if row_count > 2_000_000:
        df_merged = df_merged.iloc[::100]
    elif row_count > 500_000:
        df_merged = df_merged.iloc[::50]
    elif row_count > 100_000:
        df_merged = df_merged.iloc[::10]

    print(f"Merged rows after downsampling: {len(df_merged)}")

    return df_merged.copy(), all_sensors


if __name__ == "__main__":

    sample_sync  = r"C:\Users\kkuis\Desktop\Vaihto\IndustrialProject\BeehiveData\Data\04_24\IRP26_Beehive_24_04_2026_11_27_07_Sync.txt"
    sample_async = r"C:\Users\kkuis\Desktop\Vaihto\IndustrialProject\BeehiveData\Data\04_24\IRP26_Beehive_24_04_2026_11_27_07_Async.txt"
    output_png   = r"C:\Users\kkuis\Desktop\Vaihto\IndustrialProject\BeehiveData\Plots3\beehive_04_24_7test_summary"

    merged_data, sensors = process_sync_and_async(sample_sync, sample_async)

    if merged_data is None:
        print(f"Error: {sensors}")
        exit()

    merged_data = calculate_health_index(merged_data)

    print(merged_data[["Time", "HealthIndex", "Status"]].tail())

    plot_date_label = merged_data["Time"].dt.strftime("%d.%m.%Y").iloc[0]

    save_combined_plots(
        merged_data,
        sensors,
        output_path=output_png + ".png",
        date_label=plot_date_label
    )

    save_health_index_plot(
        merged_data,
        output_path=output_png + "_health.png",
        date_label=plot_date_label
    )