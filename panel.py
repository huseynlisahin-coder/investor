"""Veb paneli (tək HTML səhifə) yaradır."""
from html import escape
from analiz import komissiya, budce

CSS = """
:root{--fon:#f6f7f9;--kart:#fff;--yazi:#17202a;--solgun:#5d6875;--xett:#e3e6ea;--yasil:#0a7a4b;--qirmizi:#b3261e}
@media(prefers-color-scheme:dark){:root{--fon:#101418;--kart:#191f26;--yazi:#e8ecf0;--solgun:#9aa5b1;--xett:#2c343d;--yasil:#4cc38a;--qirmizi:#ff8a80}}
body{font:15px/1.5 system-ui,sans-serif;background:var(--fon);color:var(--yazi);margin:0;padding:20px;max-width:960px;margin:auto}
section{background:var(--kart);border:1px solid var(--xett);border-radius:12px;padding:16px;margin:16px 0}
.sur{overflow-x:auto}table{width:100%;border-collapse:collapse;white-space:nowrap}
th,td{padding:8px;text-align:right;border-bottom:1px solid var(--xett)}th:first-child,td:first-child{text-align:left}
th,small{color:var(--solgun)}.a{color:var(--yasil)}.b{color:var(--qirmizi)}
"""


def faiz(x):
    return f'<span class="{"a" if x >= 0 else "b"}">{x:+.1f}%</span>'


def qur(netice, cfg, yaranma, xetalar):
    uzun, riskli = budce(cfg)
    h = [f'<!doctype html><html lang="az"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         f'<title>İnvestisiya paneli</title><style>{CSS}</style><h1>İnvestisiya paneli</h1>'
         f'<small>Yenilənib: {escape(yaranma)}</small>']
    h.append(f'<section><h2>Aylıq büdcə</h2><p>Uzunmüddətli: <b>${uzun:.0f}</b> · Yüksək riskli: <b>${riskli:.0f}</b></p><div class="sur"><table>'
             '<tr><th>Uzunmüddətli hissə</th><th>Hər alış</th><th>Aylıq komissiya</th><th>Büdcədən payı</th></tr>')
    for say in (1, 2, 4):
        hisse = uzun / say
        k = komissiya(hisse, cfg["broker"]) * say
        h.append(f'<tr><td>{say} alışa bölünsə</td><td>${hisse:.2f}</td><td>${k:.2f}</td><td>{k / uzun * 100:.1f}%</td></tr>')
    h.append('</table></div><small>Komissiya config.json-dakı broker tarifi ilə hesablanır (səhm və ETF üçün). '
             'Məbləğə komissiyanın daxil olub-olmadığını, satış, köçürmə və valyuta xərclərini brokerdə yoxlayın. '
             'Kripto komissiyası fərqlidir.</small></section>')
    for qrup, siyahi in netice.items():
        h.append(f'<section><h2>{escape(qrup)}</h2><div class="sur"><table><tr><th>Aktiv</th><th>Bal</th><th>Qiymət</th>'
                 '<th>1 il</th><th>200 günlük trend</th><th>Risk</th><th>Ən böyük düşüş</th><th>Son tarix</th></tr>')
        for r in sorted(siyahi, key=lambda r: -r["bal"]):
            trend = "Üstündə" if r["qiymet"] > r["ort200"] else "Altında"
            h.append(f'<tr><td><b>{escape(r["simvol"])}</b><br><small>{escape(cfg.get("adlar", {}).get(r["simvol"], ""))}</small></td><td>{r["bal"]}</td><td>${r["qiymet"]:,.2f}</td>'
                     f'<td>{faiz(r["getiri_1il"])}</td><td>{trend}</td><td>{r["risk"]}</td>'
                     f'<td>{r["en_boyuk_dusus"]:.0f}%</td><td>{r["tarix"]}</td></tr>')
        h.append('</table></div></section>')
    if xetalar:
        h.append(f'<section><b>Məlumatı alınmayan aktivlər:</b> {escape(", ".join(xetalar))}</section>')
    h.append('<section><h2>Balı necə oxumalı</h2><p>Bal (0–100): trend 40, son 1 ilin gəliri 20, dəyişkənliyin azlığı 20, '
             'düşüşün azlığı 20. “Ən böyük düşüş” yüklənən dövrdə (təxminən 3 il) zirvədən ən dərin enişdir.</p>'
             '<p><b>Bu, alış tövsiyəsi deyil.</b> Bal yalnız keçmiş qiymətlərə baxır; şirkətin gəliri, borcu və '
             'qiymətinin baha olub-olmaması nəzərə alınmır. Fərqli qrupların ballarını müqayisə edərkən ehtiyatlı olun.</p></section></html>')
    return "".join(h)
