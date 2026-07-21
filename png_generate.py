import os
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd


def save_combined_plots(df_clean, sensor_cols, output_path="beehive_summary.png", date_label=""):
    """
    Optimized stacked subplot renderer for large sensor datasets.
    """

    if df_clean is None or len(df_clean) == 0:
        print("No data available to plot.")
        return False

    df_clean = df_clean.copy()

    # -----------------------------
    # FAST TIME-BASED DOWNSAMPLING
    # -----------------------------
    MAX_POINTS = 4000

    if len(df_clean) > MAX_POINTS:
        # uniform sampling instead of step-based (more stable visually)
        df_clean = df_clean.iloc[:: max(1, len(df_clean) // MAX_POINTS)].copy()

    num_sensors = len(sensor_cols)

    fig, axes = plt.subplots(
        nrows=num_sensors,
        ncols=1,
        figsize=(12, max(2.5, 1.6 * num_sensors)),  # tighter height
        sharex=True,
    )

    fig.subplots_adjust(bottom=0.06)

    if num_sensors == 1:
        axes = [axes]

    # -----------------------------
    # PLOTTING
    # -----------------------------
    for i, sensor in enumerate(sensor_cols):
        ax = axes[i]

        is_env = any(x in sensor.lower() for x in ["temp", "humidity", "pressure"])
        color = "darkorange" if is_env else "black"

        ax.plot(
            df_clean["Time"],
            df_clean[sensor],
            linewidth=0.8,
            color=color
        )

        ax.set_title(sensor, fontsize=10, loc="left")
        ax.grid(True, alpha=0.25, linestyle="--")

        # Hide x labels except bottom plot
        if i != num_sensors - 1:
            ax.tick_params(labelbottom=False)

    # -----------------------------
    # CLEAN TIME AXIS FORMATTING
    # -----------------------------
    ax = axes[-1]

    locator = mdates.AutoDateLocator(minticks=4, maxticks=8)
    formatter = mdates.DateFormatter("%H:%M:%S")

    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(formatter)

    plt.setp(
        ax.get_xticklabels(),
        rotation=20,
        ha="right"
    )

    # -----------------------------
    # DATE LABEL
    # -----------------------------
    if date_label:
        fig.text(
            0.01, 0.01,
            date_label,
            ha='left',
            va='bottom',
            fontsize=9,
            color='gray',
            style='italic'
        )

    # -----------------------------
    # SAVE OPTIMIZED
    # -----------------------------
    try:
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)

        plt.savefig(
            output_path,
            dpi=150,
            bbox_inches="tight",
            pad_inches=0.2  # 🔥 reduces outer whitespace
        )
        plt.close(fig)

        print(f"✓ Saved optimized plot → {output_path}")
        return True

    except Exception as e:
        print(f"✗ Failed to save plot: {e}")
        plt.close(fig)
        return False

def save_health_index_plot(
    df,
    output_path="health_index.png",
    date_label=""
):
    """
    Creates a dedicated Health Index chart.
    """

    if "HealthIndex" not in df.columns:
        print("HealthIndex column not found.")
        return False

    fig, ax = plt.subplots(
        figsize=(14, 5)
    )

    # -----------------------------
    # HEALTH ZONES
    # -----------------------------

    # Replace the health zones and axis limits section with:

    # Health zones with labeled boundaries
    ax.axhspan(80, 100, alpha=0.15, color='green')
    ax.axhspan(50, 80, alpha=0.15, color='orange')  # updated to match your 50 threshold
    ax.axhspan(0, 50, alpha=0.15, color='red')

    # Zone labels on the right
    ax.text(1.01, 90, 'Healthy\n(80–100)', transform=ax.get_yaxis_transform(),
            fontsize=8, color='green', va='center')
    ax.text(1.01, 65, 'Monitor\n(50–79)', transform=ax.get_yaxis_transform(),
            fontsize=8, color='darkorange', va='center')
    ax.text(1.01, 25, 'Critical\n(0–49)', transform=ax.get_yaxis_transform(),
            fontsize=8, color='red', va='center')

    # Give headroom above 100 so the line isn't glued to the ceiling
    ax.set_ylim(-2, 108)

    # Horizontal lines at zone boundaries
    ax.axhline(80, color='green', linewidth=0.6, linestyle='--', alpha=0.5)
    ax.axhline(50, color='orange', linewidth=0.6, linestyle='--', alpha=0.5)

    # Y-axis ticks only at meaningful points
    ax.set_yticks([0, 20, 40, 50, 60, 80, 100])

    # Add this after the ax.set_yticks line and before the TIME FORMATTING section

    health = df["HealthIndex"].values
    times = df["Time"].values

    for i in range(len(health) - 1):
        val = health[i]
        if pd.isna(val):
            continue
        color = 'green' if val >= 80 else ('darkorange' if val >= 50 else 'red')
        ax.plot(times[i:i + 2], health[i:i + 2], color=color, linewidth=1.5)

    # -----------------------------
    # TIME FORMATTING
    # -----------------------------

    locator = mdates.AutoDateLocator(
        minticks=4,
        maxticks=8
    )

    formatter = mdates.DateFormatter(
        "%H:%M:%S"
    )

    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(formatter)

    plt.setp(
        ax.get_xticklabels(),
        rotation=20,
        ha="right"
    )

    # -----------------------------
    # DATE LABEL
    # -----------------------------

    if date_label:
        fig.text(
            0.01,
            0.01,
            date_label,
            ha="left",
            va="bottom",
            fontsize=9,
            color="gray",
            style="italic"
        )

    plt.tight_layout()

    plt.savefig(
        output_path,
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(fig)

    print(
        f"✓ Saved health index plot → {output_path}"
    )

    return True