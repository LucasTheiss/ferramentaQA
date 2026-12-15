import os
from flask import Flask
from flask_mail import Mail
from flask_wtf.csrf import CSRFProtect
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

mail = Mail()
csrf = CSRFProtect()

def create_app(test_config=None):
    app = Flask(
                __name__,
                instance_relative_config=True,
                template_folder='../templates',
                static_folder='../static'
            )

    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY"),
        DATABASE_URL=os.getenv("DATABASE_URL"),
        MAIL_SERVER=os.getenv("MAIL_SERVER"),
        MAIL_PORT=int(os.getenv("MAIL_PORT", 587)),
        MAIL_USE_TLS=os.getenv("MAIL_USE_TLS", "true").lower() == "true",
        MAIL_USE_SSL=os.getenv("MAIL_USE_SSL", "false").lower() == "true",
        MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
        MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    )
    if test_config:
        app.config.update(test_config)

    for key in ('SECRET_KEY', 'DATABASE_URL'):
        if not app.config.get(key):
            raise RuntimeError(f'Variavel de ambiente {key} nao definida (veja o .env.example).')

    mail.init_app(app)
    csrf.init_app(app)

    from . import db
    db.init_app(app)

    from . import auth
    from . import checklists
    from . import notificacoes

    app.register_blueprint(auth.bp)
    app.register_blueprint(checklists.bp)
    app.register_blueprint(notificacoes.bp)

    app.add_url_rule('/', endpoint='index')
    
    @app.template_filter('to_datetime')
    def to_datetime(value, fmt="%Y-%m-%d %H:%M:%S"):
        return datetime.strftime(value, fmt)

    @app.after_request
    def add_security_headers(response):
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        # content security policy
        # csp = (
        #     "default-src 'self';"
        #     "script-src 'self' https://cdn.jsdelivr.net;"
        #     "style-src 'self' https://cdn.jsdelivr.net https://fonts.googleapis.com 'unsafe-inline';"
        #     "font-src 'self' https://fonts.gstatic.com;"
        #     "img-src 'self' data:;"
        # )
        # response.headers['Content-Security-Policy'] = csp
        return response

    return app