import numpy as np
import pandas as pd


# =====================================================
# MAIN BROOD TEMPERATURE SCORE (40 points)
# =====================================================

def brood_score(temp):
    if pd.isna(temp) or temp < -100:  # sensor fault
        return 0, True
    if 34 <= temp <= 36:
        return 40, False
    elif 33 <= temp < 34 or 36 < temp <= 37:
        return 30, False
    elif 32 <= temp < 33 or 37 < temp <= 38:
        return 15, False
    return 0, False


# =====================================================
# DRONE BROOD TEMPERATURE SCORE (15 points)
# =====================================================

def drone_score(temp):
    if pd.isna(temp) or temp < -100:  # sensor fault
        return 0, True
    if 27 <= temp <= 34:
        return 15, False
    elif 24 <= temp < 27 or 34 < temp <= 36:
        return 10, False
    elif temp < 24 or temp > 36:
        return 5, False
    return 0, False


# =====================================================
# HUMIDITY SCORE (20 points)
# =====================================================

def humidity_score(h):
    if pd.isna(h) or h == 0:  # sensor dropout
        return 0, True
    if 55 <= h <= 75:
        return 20, False
    elif 45 <= h < 55 or 75 < h <= 85:
        return 10, False
    return 0, False


# =====================================================
# ACOUSTIC SCORE (25 points)
# Uses absolute amplitude of signal
# =====================================================

def calculate_acoustic_score(signal, time_index):
    # 5-minute rolling RMS amplitude
    df_tmp = pd.DataFrame({'val': signal.values}, index=time_index)
    rms = df_tmp['val'].rolling('5min', min_periods=1).apply(
        lambda x: np.sqrt(np.mean(x**2))
    )

    scores = pd.Series(index=signal.index, dtype=float)
    for i, amp in enumerate(rms.values):
        if amp <= 0.1:
            scores.iloc[i] = 25
        elif amp <= 0.5:
            scores.iloc[i] = 20
        elif amp <= 2.0:
            scores.iloc[i] = 10
        else:
            scores.iloc[i] = 0

    return scores


# =====================================================
# MAIN HEALTH INDEX
# =====================================================

def calculate_health_index(df):
    df = df.copy()

    # -------------------------------------------------
    # FIND COLUMNS
    # -------------------------------------------------
    humidity_col = None
    acoustic_col = next(c for c in df.columns if "akustik" in c.lower())
    main_brood_col = next(c for c in df.columns if "hauptbrut" in c.lower() and "temp" in c.lower())
    drone_brood_col = next(c for c in df.columns if "drohenbrut" in c.lower() and "temp" in c.lower())

    print("\nDetected Health Index columns:")
    print("Humidity :", humidity_col)
    print("Acoustic :", acoustic_col)
    print("Brood    :", main_brood_col)
    print("Drone    :", drone_brood_col)

    time_index = pd.DatetimeIndex(df["Time"])

    # -------------------------------------------------
    # BROOD SCORE
    # -------------------------------------------------
    brood_results = df[main_brood_col].apply(brood_score)
    df["BroodScore"] = brood_results.apply(lambda x: x[0])
    df["BroodFault"] = brood_results.apply(lambda x: x[1])

    # -------------------------------------------------
    # DRONE SCORE
    # -------------------------------------------------
    drone_results = df[drone_brood_col].apply(drone_score)
    df["DroneScore"] = drone_results.apply(lambda x: x[0])
    df["DroneFault"] = drone_results.apply(lambda x: x[1])

    # -------------------------------------------------
    # HUMIDITY SCORE
    # -------------------------------------------------
    if humidity_col is not None:
        humidity_results = df[humidity_col].apply(humidity_score)
        df["HumidityScore"] = humidity_results.apply(lambda x: x[0])
        df["HumidityFault"] = humidity_results.apply(lambda x: x[1])
    else:
        df["HumidityScore"] = 0
        df["HumidityFault"] = False
    # -------------------------------------------------
    # ACOUSTIC SCORE
    # -------------------------------------------------
    df["AcousticScore"] = calculate_acoustic_score(df[acoustic_col], time_index)

    # -------------------------------------------------
    # SENSOR FAULT FLAG
    # -------------------------------------------------
    df["SensorFault"] = df["BroodFault"] | df["DroneFault"]
    if humidity_col is not None:
        df["SensorFault"] |= df["HumidityFault"]
    # -------------------------------------------------
    # HEALTH INDEX (max 100)
    # -------------------------------------------------
    # In calculate_health_index, replace the current smoothing block with:

    df["HealthIndex"] = (
            df["BroodScore"]
            + df["DroneScore"]
            + df["AcousticScore"]
    )
  # NO clip here yet

    df_tmp = df[["Time", "HealthIndex"]].set_index("Time")
    df["HealthIndex"] = (
        df_tmp["HealthIndex"]
        .rolling("20s", min_periods=1)
        .mean()
        .values
    )

    df["HealthIndex"] = df["HealthIndex"].ffill().bfill().clip(0, 100)  # clip HERE only

    # Mark unreliable readings
    df.loc[df["SensorFault"], "HealthIndex"] = np.nan

    # -------------------------------------------------
    # STATUS
    # -------------------------------------------------
    conditions = [
        df["HealthIndex"] >= 80,
        df["HealthIndex"] >= 50,
    ]
    df["Status"] = np.select(
        conditions,
        ["Healthy", "Monitor"],
        default="Critical"
    )

    df.loc[df["SensorFault"], "Status"] = "SensorFault"

    return df