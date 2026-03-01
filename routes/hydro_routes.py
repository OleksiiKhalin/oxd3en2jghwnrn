from flask import Blueprint, render_template, request, jsonify
from models.linear_model import train_linear_model, predict_linear
from models.nonlinear_model import train_polynomial_models
import numpy as np
import os

# ============================================================
# Hydro Module Routes (Flask Blueprint)
# ------------------------------------------------------------
# Responsibilities:
# - Load hydro production dataset
# - Train linear & polynomial regression models
# - Serve hydro visualization page
# - Provide prediction endpoints (linear & nonlinear)
# ============================================================

# Determine project root directory dynamically
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
file_path = os.path.join(BASE_DIR, "data", "Hydro.xlsx")

hydro_bp = Blueprint("hydro", __name__)

# Train linear regression model at startup
# (avoids retraining on every request)
model_data = train_linear_model(file_path)

# Extract training data for polynomial model fitting
x = np.array(model_data["x_data"])
y = np.array(model_data["y_data"])

x_min = float(np.min(x))
x_max = float(np.max(x))

# Train polynomial regression models (degrees 2–4)
# Select best model based on training performance
poly_models = train_polynomial_models(x, y, degrees=[2,3,4])

# ------------------------------------------------------------
# Hydro Main Page
# ------------------------------------------------------------
# Renders hydro visualization and model summaries
# ------------------------------------------------------------
@hydro_bp.route("/hydro")
def hydro_page():
    return render_template(
        "hydro.html",
        **model_data,
        poly_models=poly_models,
        x_min=x_min,
        x_max=x_max
    )

# ------------------------------------------------------------
# Linear Prediction Endpoint
# ------------------------------------------------------------
# Input: river inflow (m³/s)
# Output: predicted hydro production
# ------------------------------------------------------------
@hydro_bp.route("/hydro/predict", methods=["POST"])
def predict():
    inflow = float(request.form["inflow"])

    # Physical validation: inflow cannot be negative
    if inflow < 0:
        return jsonify({
            "error": "River inflow cannot be negative."
        })

    prediction = predict_linear(
        model_data["k"],
        model_data["n"],
        inflow
    )

    return jsonify({"prediction": round(prediction, 2)})

# ------------------------------------------------------------
# Nonlinear (Polynomial) Prediction Endpoint
# ------------------------------------------------------------
# Uses best polynomial model selected at startup
# ------------------------------------------------------------
@hydro_bp.route("/hydro/predict_nl", methods=["POST"])
def predict_nl():
    inflow = float(request.form["inflow"])

    # Ensure inflow is within trained data range
    # (prevents unreliable extrapolation)
    if inflow < x_min or inflow > x_max:
        return jsonify({
            "error": f"Inflow must be between {round(x_min,2)} and {round(x_max,2)} m³/s"
        })

    coeffs = poly_models["best_model"]["coefficients"]
    prediction = np.polyval(coeffs, inflow)

    # Prevent negative physical output
    prediction = max(0, prediction)

    return jsonify({
        "prediction": round(float(prediction), 2)
    })