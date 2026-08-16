from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_moment import Moment
from flask_bootstrap import Bootstrap
from config import Config

db = SQLAlchemy()
bootstrap = Bootstrap()
login = LoginManager()
login.login_view = 'auth.login'
moment = Moment()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.static_folder = config_class.STATIC_FOLDER
    app.template_folder = config_class.TEMPLATE_FOLDER
    app.app_context().push()

    db.init_app(app)
    login.init_app(app)
    moment.init_app(app)
    bootstrap.init_app(app)

    # blueprint registration
    from app.controller.errors import errors_blueprint as errors
    app.register_blueprint(errors)
    from app.controller.auth_routes import auth_blueprint as auth
    app.register_blueprint(auth)
    from app.controller.routes import routes_blueprint as routes
    app.register_blueprint(routes)

    return app