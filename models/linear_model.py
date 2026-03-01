import numpy as np
import pandas as pd

def train_linear_model(filepath):
    df = pd.read_excel(filepath)
    df = df[["River Flow [m^3/s]", "Production [MWh/daily]"]].dropna()

    x = df.iloc[:, 0].values
    y = df.iloc[:, 1].values

    k, n = np.polyfit(x, y, 1)
    y_pred = k * x + n

    r2 = calculate_r2(y, y_pred)

    return {
        "k": k,
        "n": n,
        "r2": r2,
        "x_data": x.tolist(),
        "y_data": y.tolist()
    }

def predict_linear(k, n, inflow):
    return k * inflow + n

def calculate_r2(y, y_pred):
    ss_res = np.sum((y - y_pred) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    return 1 - (ss_res / ss_tot)