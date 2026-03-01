from flask import Flask
from flask import render_template
from routes.hydro_routes import hydro_bp
from routes.market_routes import market_bp
from routes.price_routes import price_bp


app = Flask(__name__)

app.register_blueprint(hydro_bp)
app.register_blueprint(market_bp)

app.register_blueprint(price_bp)


@app.route("/")
def home():
    return render_template("home.html")

if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)