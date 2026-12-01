"""Hesablamalar. İnternetə qoşulmur, ona görə ayrıca test edilə bilir."""
import math
from datetime import timedelta


def ortalama(x):
    return sum(x) / len(x)


def gostericiler(tarixce, kripto=False):
    """tarixce: köhnədən yeniyə [(date, bağlanış qiyməti)]. Məlumat azdırsa None."""
    il = 365 if kripto else 252  # ildəki ticarət günü
    if len(tarixce) < il + 1:
        return None
    q = [p for _, p in tarixce]
    son_tarix, son = tarixce[-1]
    evvel = [p for d, p in tarixce if d <= son_tarix - timedelta(days=365)]
    if not evvel:
        return None
    gunluk = [q[i] / q[i - 1] - 1 for i in range(len(q) - il, len(q))]
    o = ortalama(gunluk)
    deyiskenlik = math.sqrt(sum((g - o) ** 2 for g in gunluk) / (len(gunluk) - 1) * il)
    zirve, en_pis = q[0], 0.0
    for p in q:
        zirve = max(zirve, p)
        en_pis = min(en_pis, p / zirve - 1)
    # 50 və 200 günlük ortalama
    return {
        "qiymet": son,
        "tarix": son_tarix.isoformat(),
        "getiri_1il": (son / evvel[-1] - 1) * 100,
        "ort50": ortalama(q[-50:]),
        "ort200": ortalama(q[-200:]),
        "deyiskenlik": deyiskenlik * 100,
        "en_boyuk_dusus": en_pis * 100,
    }


def sinirla(x):
    return max(0.0, min(1.0, x))


def bal(g):
    """0-100. Yalnız keçmiş qiymətə əsaslanır, gələcəyi proqnozlaşdırmır."""
    b = 0.0
    b += 25 if g["qiymet"] > g["ort200"] else 0
    b += 15 if g["ort50"] > g["ort200"] else 0
    b += 20 * sinirla(g["getiri_1il"] / 30)                  # 30%+ = tam bal
    b += 20 * sinirla((80 - g["deyiskenlik"]) / 65)          # 15% və az = tam bal
    b += 20 * sinirla((80 + g["en_boyuk_dusus"]) / 65)       # -15% və yaxşı = tam bal
    return round(b)


def risk(g):
    v = g["deyiskenlik"]
    return "Aşağı" if v < 20 else "Orta" if v < 35 else "Yüksək" if v < 60 else "Çox yüksək"


def komissiya(mebleg, broker):
    return min(max(mebleg * broker["faiz"] / 100, broker["minimum_usd"]), broker["maksimum_usd"])


def budce(cfg):
    umumi = cfg["ayliq_budce_usd"]
    riskli = umumi * cfg["riskli_hisse_faiz"] / 100
    return umumi - riskli, riskli


def siqnallar(koinler, qaydalar):
    """CoinGecko /coins/markets cavabından qeyri-adi hərəkətləri seçir."""
    netice = []
    for k in koinler:
        deyer = k.get("market_cap") or 0
        hecm = k.get("total_volume") or 0
        if deyer < qaydalar["min_bazar_deyeri_usd"] or hecm < qaydalar["min_gunluk_hecm_usd"]:
            continue  # kiçik və az likvid koinlər: manipulyasiya riski yüksəkdir
        s1 = k.get("price_change_percentage_1h_in_currency") or 0
        s24 = k.get("price_change_percentage_24h_in_currency") or 0
        if abs(s1) < qaydalar["deyisme_1saat_faiz"] and abs(s24) < qaydalar["deyisme_24saat_faiz"]:
            continue
        netice.append({
            "id": k["id"], "ad": k["name"], "simvol": k["symbol"].upper(),
            "qiymet": k["current_price"], "s1": s1, "s24": s24,
            "yuksek_hecm": hecm / deyer >= qaydalar["yuksek_hecm_nisbeti"],
            "istiqamet": "yuxarı" if (s1 if abs(s1) >= qaydalar["deyisme_1saat_faiz"] else s24) > 0 else "aşağı",
        })
    return netice


def tekrarsiz(liste, gonderilen, indi, saat):
    """Eyni koin və istiqamət üçün müəyyən müddətdə yalnız bir mesaj."""
    yeni = []
    for s in liste:
        acar = f'{s["id"]}:{s["istiqamet"]}'
        if indi - gonderilen.get(acar, 0) >= saat * 3600:
            yeni.append(s)
    return yeni
