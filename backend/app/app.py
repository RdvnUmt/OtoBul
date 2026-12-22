from flask import Flask, request, session
from flask_cors import CORS
from app.extensions.tools import toolbar
import pymysql
from flask_bcrypt import Bcrypt
from datetime import timedelta
import os
import secrets

pymysql.install_as_MySQLdb()


def create_app():
    app = Flask(__name__)

    app.config['SQLALCHEMY_DATABASE_URI'] = ''
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    # Anahtar ortam değişkeninden okunur. Verilmezse her çalıştırmada rastgele
    # üretilir (yeniden başlatınca oturumlar kapanır).
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
    app.permanent_session_lifetime = timedelta(days=14)
    CORS(app)

    bcrypt = Bcrypt(app)
    


    @app.errorhandler(404)
    def handle_exception(e):
        return f"Error 404 Not Found!",404
    
    @app.errorhandler(400)
    def handle_exception(e):
        return f"Error 400 Bad Request!",400
    
    @app.errorhandler(401)
    def handle_exception(e):
        return f"Error 401 Not Authorized!",401
    
    @app.errorhandler(403)
    def handle_exception(e):
        return f"Error 403 Forbidden!",403

    @app.errorhandler(500)
    def handle_exception(e):
        return f"Error 500 Internal server error!",500
    
    @app.errorhandler(502)
    def handle_exception(e):
        return f"Error 502 Bad gateway!",502
    
    @app.errorhandler(503)
    def handle_exception(e):
        return f"Error 503 Service Unavailable!",503

    @app.errorhandler(ValueError)
    def handle_value_error(e):
        # utils.column() geçersiz alan adlarını burada 400'e çevirir.
        return f"Error 400 Bad Request! {e}",400



    from app.blueprints.favori.routes import favori_route
    from app.blueprints.user.routes import user_route
    from app.blueprints.adress.routes import adress_route
    from app.blueprints.otomobil.routes import otomobil_route
    from app.blueprints.motosiklet.routes import motosiklet_route
    from app.blueprints.karavan.routes import karavan_route
    from app.blueprints.tir.routes import tir_route
    from app.blueprints.devre_mulk.routes import devre_mulk_route
    from app.blueprints.turistik.routes import turistik_tesis_route
    from app.blueprints.konut.routes import konut_ilan_route
    from app.blueprints.arsa.routes import arsa_route
    from app.blueprints.tahmin.routes import tahmin_route


    app.register_blueprint(user_route,url_prefix='/user') 
    app.register_blueprint(favori_route, url_prefix = '/favori')
    app.register_blueprint(adress_route, url_prefix = '/adres')
    app.register_blueprint(otomobil_route, url_prefix = '/otomobil')
    app.register_blueprint(motosiklet_route, url_prefix = '/motosiklet')
    app.register_blueprint(karavan_route, url_prefix = '/karavan')
    app.register_blueprint(tir_route, url_prefix = '/tir')
    app.register_blueprint(devre_mulk_route, url_prefix = '/devre')
    app.register_blueprint(turistik_tesis_route, url_prefix = '/turistik')
    app.register_blueprint(konut_ilan_route, url_prefix = '/konut')
    app.register_blueprint(arsa_route, url_prefix = '/arsa')
    app.register_blueprint(tahmin_route, url_prefix = '/tahmin')


    from app.blueprints.user.controller import get_user_controller, add_user_controller    

    @app.route('/login',methods=['POST'])
    def login():
        data = request.get_json(silent=True) or {}
        email = data.get('email')
        sifre = data.get('sifre')
        if not email or not sifre:
            return "Lütfen e-posta ve şifre giriniz", 400

        # Yalnızca e-postaya göre ara: kullanici_id ile giriş yapılamasın.
        user = get_user_controller({'email': email})[0]
        if isinstance(user, dict) and user.get('email') == email \
                and bcrypt.check_password_hash(user['sifre'], sifre):
            session.permanent = True
            # Şifre özeti oturumda tutulmaz.
            session["user"] = {k: v for k, v in user.items() if k != 'sifre'}

            return str(user['kullanici_id']),200
        else:
            return "Şifre veya maili yanlış girdiniz", 400

    @app.route('/user', methods=['GET'])
    def user():
        
        if "user" in session:
            return session["user"], 200
        else: 
            return "User bulunamadı", 200

    @app.route('/logout')
    def logout():
        session.pop("user", None)
        return "Logout başarılı",200


    @app.route('/signup',methods=['POST'])
    def signup():
        data = request.get_json()
        sifre = data['sifre']

        hashed_sifre = bcrypt.generate_password_hash(sifre)
        data['sifre'] = hashed_sifre

        response = add_user_controller(data)

        return response



    toolbar.init_app(app)

    return app




