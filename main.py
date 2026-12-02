"""İstifadə:  python main.py hesabat   |   python main.py xeberdarliq"""
import json, os, sys, time
from datetime import datetime, timezone
from pathlib import Path

import requests

import analiz, panel, portfel

KOK = Path(__file__).parent
cfg = json.loads((KOK / "config.json").read_text(encoding="utf-8"))


def telegram(metn):
    token, chat = os.getenv("TELEGRAM_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("Telegram qurulmayıb, mesaj:\n" + metn)
        return
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          json={"chat_id": chat, "text": metn}, timeout=30)
    except requests.RequestException:
        sys.exit("Telegram-a qoşulmaq alınmadı")  # ünvanda token var, xətanı çap etmirik
    if not r.ok:
        sys.exit(f"Telegram xətası: {r.status_code}")


def tarixce_al(simvol):
    import yfinance as yf
    df = yf.Ticker(simvol).history(period="3y", auto_adjust=True)
    return [(t.date(), float(p)) for t, p in df["Close"].dropna().items()]


def hesabat():
    netice, xetalar = {}, []
    bu_gun = datetime.now(timezone.utc).date()
    for qrup, simvollar in cfg["aktivler"].items():
        for s in simvollar:
            try:
                t = tarixce_al(s)
                if qrup == "Kripto":
                    t = [x for x in t if x[0] < bu_gun]  # bitməmiş gün çıxarılır
                g = analiz.gostericiler(t, kripto=qrup == "Kripto")
                if g is None:
                    raise ValueError("kifayət qədər tarixçə yoxdur")
                if (bu_gun - t[-1][0]).days > 7:
                    raise ValueError("məlumat köhnədir")
                netice.setdefault(qrup, []).append(
                    {**g, "simvol": s, "bal": analiz.bal(g), "risk": analiz.risk(g)})
            except Exception as e:
                print(f"{s}: {e}")
                xetalar.append(s)
            time.sleep(1)
    if not netice:
        telegram("⚠️ Hesabat hazırlanmadı: qiymət məlumatı alınmadı.")
        sys.exit(1)
    (KOK / "site").mkdir(exist_ok=True)
    yaranma = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    (KOK / "site" / "index.html").write_text(panel.qur(netice, cfg, yaranma, xetalar), encoding="utf-8")
    metn = ["📊 Həftəlik icmal (texniki bal, tövsiyə deyil)"]
    for qrup, siyahi in netice.items():
        ust = sorted(siyahi, key=lambda r: -r["bal"])
        ad = lambda s: cfg.get("adlar", {}).get(s, s)
        metn.append(f"\n{qrup}:\n" + "\n".join(f'• {r["simvol"]} ({ad(r["simvol"])}): {r["bal"]}/100, risk: {r["risk"].lower()}' for r in ust))
    if xetalar:
        metn.append("\nMəlumatı alınmadı: " + ", ".join(xetalar))
    if os.getenv("HESABAT_GONDER", "1") == "1":
        telegram("\n".join(metn))
        portfel.gonder(os.getenv("PORTFEL"), tarixce_al, telegram)


def xeberdarliq():
    basliq = {}
    if os.getenv("COINGECKO_KEY"):
        basliq["x-cg-demo-api-key"] = os.environ["COINGECKO_KEY"]
    r = requests.get("https://api.coingecko.com/api/v3/coins/markets", headers=basliq, timeout=30, params={
        "vs_currency": "usd", "order": "market_cap_desc", "per_page": 100, "page": 1,
        "price_change_percentage": "1h,24h"})
    r.raise_for_status()
    q = cfg["xeberdarliq"]
    yol = KOK / "state" / "gonderilen.json"
    gonderilen = json.loads(yol.read_text()) if yol.exists() else {}
    indi = time.time()
    yeni = analiz.tekrarsiz(analiz.siqnallar(r.json(), q), gonderilen, indi, q["tekrar_etme_saat"])
    for i in range(0, len(yeni), 10):  # uzun mesajları hissələrə bölür
        hisse = yeni[i:i + 10]
        setirler = ["🚨 Kriptoda kəskin hərəkət"]
        for s in hisse:
            setirler.append(f'\n{"🟢" if s["istiqamet"] == "yuxarı" else "🔴"} {s["ad"]} ({s["simvol"]}): ${s["qiymet"]:,}'
                            f'\n1 saat: {s["s1"]:+.1f}% | 24 saat: {s["s24"]:+.1f}%'
                            + ("\nHəcm bazar dəyərinə nisbətən yüksəkdir" if s["yuksek_hecm"] else ""))
        setirler.append("\n⚠️ Bu, alış siqnalı deyil. Hərəkət artıq baş verib; pump-and-dump ola bilər.")
        telegram("\n".join(setirler))
        for s in hisse:
            gonderilen[f'{s["id"]}:{s["istiqamet"]}'] = indi
        yol.parent.mkdir(exist_ok=True)
        yol.write_text(json.dumps(gonderilen))
    print(f"{len(yeni)} yeni siqnal")


if __name__ == "__main__":
    emr = sys.argv[1] if len(sys.argv) > 1 else ""
    {"hesabat": hesabat, "xeberdarliq": xeberdarliq}.get(emr, lambda: sys.exit(__doc__))()
