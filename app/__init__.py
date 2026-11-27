from flask import Flask, render_template
from app.auth import auth
from app.timesheets import timesheets

def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")

    app.config["SECRET_KEY"] = "local-development-key"

    app.register_blueprint(auth)
    app.register_blueprint(timesheets)


    @app.route("/")
    def home():
        return render_template("index.html")

    @app.route("/health")
    def health():
        return {"status": "healthy"}, 200

    return app
