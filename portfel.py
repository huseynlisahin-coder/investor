"""Şəxsi portfel hesabı. Nəticə yalnız Telegram-a gedir, panelə və jurnala yazılmır."""
import json, time

SINAQ = "VOO"  # müqayisə üçün S&P 500 ETF


def tapsin(tarixce, tarix):
    """Verilən gündə və ya ondan sonrakı ilk ticarət günündə bağlanış qiyməti."""
    for d, p in tarixce:
        if d.isoformat() >= tarix:
            return p
    return None


def hesabla(poz, qiymetler, voo):
    """poz: [{simvol, miqdar, umumi_usd (komissiyasız), komissiya, tarix?}]"""
    setirler, xerc_cem, indi_cem, voo_xerc, voo_indi = [], 0.0, 0.0, 0.0, 0.0
    for p in poz:
        s = p["simvol"]
        ad = p.get("ad", s)
        xerc = float(p["umumi_usd"]) + float(p.get("komissiya", 0))
        q = qiymetler.get(s)
        if q is None:
            setirler.append(f"• {s} ({ad}): qiymət alınmadı")
            continue
        indi = float(p["miqdar"]) * q
        pl = indi - xerc
        sətr = f"• {s} ({ad})\n  xərc ${xerc:,.2f} → indi ${indi:,.2f}: {pl:+,.2f}$ ({pl / xerc * 100:+.1f}%)"
        t = p.get("tarix")
        if t and voo:
            voo_alis = tapsin(voo, t)
            if voo_alis:
                voo_dəyər = xerc * voo[-1][1] / voo_alis
                sətr += f"\n  eyni pul {SINAQ}-da olsaydı: {(voo_dəyər / xerc - 1) * 100:+.1f}%"
                voo_xerc += xerc
                voo_indi += voo_dəyər
        setirler.append(sətr)
        xerc_cem += xerc
        indi_cem += indi
    if xerc_cem:
        pl = indi_cem - xerc_cem
        setirler.append(f"\nCəm: xərc ${xerc_cem:,.2f} → indi ${indi_cem:,.2f}: {pl:+,.2f}$ ({pl / xerc_cem * 100:+.1f}%)")
    if voo_xerc:
        setirler.append(f"Tarixi olan alışlar {SINAQ}-da olsaydı: {(voo_indi / voo_xerc - 1) * 100:+.1f}%")
    return "\n".join(setirler)


def gonder(ham, tarixce_al, telegram):
    if not ham:
        return
    try:
        poz = json.loads(ham)
        simvollar = {p["simvol"] for p in poz}
        for p in poz:
            float(p["miqdar"]); float(p["umumi_usd"])
    except Exception:
        telegram("⚠️ PORTFEL oxunmadı: mətndə səhv var.")
        return
    qiymetler, voo = {}, None
    for s in sorted(simvollar | {SINAQ}):
        try:
            t = tarixce_al(s)
            if s == SINAQ:
                voo = t
            if s in simvollar:
                qiymetler[s] = t[-1][1]
        except Exception:
            pass
        time.sleep(1)
    telegram("💼 Portfelim (keçmiş qiymətlərə görə hesab, tövsiyə deyil)\n\n" + hesabla(poz, qiymetler, voo)
             + "\n\nSatış komissiyası və vergilər daxil deyil.")
