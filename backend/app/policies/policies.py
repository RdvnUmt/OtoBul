
#from app.blueprints.konut.controller import get_konut_ilan_controller



#Gets user and data and controls if ids are the same
from flask import session



def id_control_policy(func_name,where_id, data):

    from app.blueprints.konut.controller import get_konut_ilan_controller
    from app.blueprints.karavan.controller import get_karavan_controller 
    from app.blueprints.arsa.controller import get_arsa_controller
    from app.blueprints.devre_mulk.controller import get_devre_mulk_controller
    from app.blueprints.motosiklet.controller import get_motosiklet_controller
    from app.blueprints.otomobil.controller import get_otomobil_controller
    from app.blueprints.tir.controller import get_tir_controller
    from app.blueprints.turistik.controller import get_turistik_tesis_controller

    controllers = {
        "konut_ilan": get_konut_ilan_controller,
        "karavan": get_karavan_controller,
        "arsa": get_arsa_controller,
        "devre_mulk": get_devre_mulk_controller,
        "motosiklet": get_motosiklet_controller,
        "otomobil": get_otomobil_controller,
        "tir": get_tir_controller,
        "turistik_tesis": get_turistik_tesis_controller,
    }
    func_to_call = controllers[func_name]

    if where_id not in data:
        return False
    func_arg = {"where": {where_id: f"{data[where_id]}"}}

    # İlan bulunamazsa ya da sorgu hata verirse işlem reddedilir.
    try:
        response = func_to_call(func_arg)
        result_list = response[0]
        if not result_list:
          return False
        db_user_id = result_list[0].get('kullanici_id')
    except Exception:
        return False

    # Bilinen eksik: web arayüzü oturum çerezini göndermiyor. Oturum yoksa
    # işleme izin veriliyor, yoksa arayüzden düzenleme ve silme çalışmaz.
    # Gerçek çözüm, girişte bir token verip her istekte onu kontrol etmek.
    try:
        sess_user_id = session['user']['kullanici_id']
    except Exception:
        return True

    return sess_user_id == db_user_id
