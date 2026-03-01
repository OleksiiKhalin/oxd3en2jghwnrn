import numpy as np

def calculate_r2(y, y_pred):
    ss_res = np.sum((y - y_pred) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    return 1 - (ss_res / ss_tot)


def train_polynomial_models(x, y, degrees=[2, 3, 4]):

    models = []

    for d in degrees:
        coeffs = np.polyfit(x, y, d)
        y_pred = np.polyval(coeffs, x)
        r2 = calculate_r2(y, y_pred)

        models.append({
            "degree": d,
            "coefficients": coeffs.tolist(),
            "r2": r2
        })

    # find best model by R²
    best_model = max(models, key=lambda m: m["r2"])

    return {
        "all_models": models,
        "best_model": best_model
    }