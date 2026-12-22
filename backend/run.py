import os

from app.app import create_app

flask_app = create_app()

if __name__ == '__main__':
    # Hata ayıklama modu yalnızca FLASK_DEBUG=1 ile açılır; sunucu yalnızca bu bilgisayardan erişilir.
    flask_app.run(host=os.environ.get("HOST", "127.0.0.1"), port=8080,
                  debug=os.environ.get("FLASK_DEBUG") == "1")

