"""Genera las páginas por intención (billar, cumpleaños, despedida, empresa, salir) en es/en/fr/ca.
Uso: python3 tools/gen_intenciones.py  (desde la raíz del repo)
Datos: solo hechos ya publicados en el sitio. Reseñas: texto literal de resenas.html."""
import re, json, html, datetime, pathlib
R = pathlib.Path(__file__).resolve().parent.parent
D = "https://inconfidencebymiles.com/"
LG = ["es", "en", "fr", "ca"]
sfx = lambda l: "" if l == "es" else "-" + l
P = "./assets/photos/"

SLUG = {"billar": "bar-billar-barcelona", "cumple": "cumpleanos-barcelona", "despedida": "despedida-barcelona",
        "empresa": "fiesta-empresa-barcelona", "salir": "salir-noche-barcelona"}
KIND = {"billar": "walk", "salir": "walk", "cumple": "group", "despedida": "group", "empresa": "group"}
IMG = {"billar": "zona-miles-billar-new.jpg", "cumple": "event-table-crowd.jpg", "despedida": "event-party.jpg",
       "empresa": "corporate-networking.jpg", "salir": "couple-toasting-miles.jpg"}
REV = {"billar": ["Montserrat B.|Noviembre 2024", "Mellow T.|Agosto 2024", "Pape C.|Octubre 2025"],
       "cumple": ["Samuel R.|Febrero 2026", "Nicola S.|Abril 2026", "Josep U.|Diciembre 2025"],
       "despedida": ["Amalia F.|Abril 2026", "Pablo M.|Marzo 2025"],
       "empresa": ["Roberta M.|Diciembre 2025", "Anna S.|Marzo 2025", "Kim M.|Septiembre 2025"],
       "salir": ["Júlia A.|Mayo 2025", "Vicente M.|Diciembre 2025", "Gaelle M.|Diciembre 2024"]}
# preguntas reutilizadas de las páginas existentes (índices)
SHARED = {"billar": [1, 5], "salir": [3, 4, 5], "cumple": [0, 1, 3, 2, 6], "despedida": [0, 1, 2, 6], "empresa": [0, 1, 5, 6]}
NAME = {
 "billar": dict(es="Bar con billar", en="Pool table bar", fr="Bar avec billard", ca="Bar amb billar"),
 "cumple": dict(es="Cumpleaños", en="Birthdays", fr="Anniversaires", ca="Aniversaris"),
 "despedida": dict(es="Despedidas", en="Hen & stag parties", fr="EVJF et EVG", ca="Comiats"),
 "empresa": dict(es="Fiestas de empresa", en="Company parties", fr="Fêtes d'entreprise", ca="Festes d'empresa"),
 "salir": dict(es="Salir de noche", en="A night out", fr="Sortir le soir", ca="Sortir de nit"),
 "priv": dict(es="Privatizar un espacio", en="Private hire", fr="Privatiser un espace", ca="Privatitzar un espai")}
UI = {
 "plans": dict(es="Planes", en="Plans", fr="Vos soirées", ca="Plans"),
 "rev_l": dict(es="Reseñas", en="Reviews", fr="Avis", ca="Ressenyes"),
 "rev_h": dict(es="Lo cuentan quienes ya vinieron", en="From people who have been", fr="Ceux qui sont venus en parlent", ca="Ho expliquen els qui ja han vingut"),
 "rev_s": dict(es="Clientes con reserva de grupo o evento. Texto original, sin traducir.", en="From guests with a group or event booking. Original wording, not translated.",
   fr="Clients ayant réservé pour un groupe ou un événement. Texte original, non traduit.", ca="Clients amb reserva de grup o esdeveniment. Text original, sense traduir."),
 "rev_a": dict(es="Ver las 81 reseñas", en="See all 81 reviews", fr="Voir les 81 avis", ca="Veure les 81 ressenyes"),
 "more": dict(es="Más planes en MILES", en="More at MILES", fr="Autres idées chez MILES", ca="Més plans a MILES")}
TIPO = {"Cumpleaños": dict(es="Cumpleaños", en="Birthday", fr="Anniversaire", ca="Aniversari"),
 "Afterwork": dict.fromkeys(LG, "Afterwork"),
 "Despedida": dict(es="Despedida", en="Hen/stag party", fr="EVJF/EVG", ca="Comiat"),
 "Evento profesional": dict(es="Evento profesional", en="Company event", fr="Événement professionnel", ca="Esdeveniment professional"),
 "Copas entre amigos": dict(es="Copas entre amigos", en="Drinks with friends", fr="Verre entre amis", ca="Copes entre amics")}
MES = {"es": None, "en": "January February March April May June July August September October November December".split(),
 "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(),
 "ca": "gener febrer març abril maig juny juliol agost setembre octubre novembre desembre".split()}
MESES = "Enero Febrero Marzo Abril Mayo Junio Julio Agosto Septiembre Octubre Noviembre Diciembre".split()

exec((R / "tools" / "intenciones_textos.py").read_text(), globals())  # define T

e = lambda s: html.escape(s, quote=False)
def ld(s): return [json.loads(x) for x in re.findall(r'(?s)<script type="application/ld\+json">(.*?)</script>', s)]
def section(s, i): return re.search(r'(?s)<section class="[^"]*" id="%s">.*?</section>' % i, s).group(0)
def sub1(p, r, s):
    s, n = re.subn(p, lambda m: r, s, count=1, flags=re.S); assert n == 1, p; return s

RES = (R / "resenas.html").read_text()
def review(key, l):
    n, d = key.split("|")
    for a in re.findall(r'(?s)<article class="rc".*?</article>', RES):
        g = lambda c: html.unescape(re.sub(r"\s+", " ", re.search(r'(?s)class="%s">(.*?)</' % c, a).group(1))).strip()
        if g("rc__name") == n and g("rc__date") == d:
            chip = g("rc__chip").split(" · "); m, y = d.split()
            date = d if l == "es" else MES[l][MESES.index(m)] + " " + y
            p = chip[1].replace("pers.", {"en": "guests"}.get(l, "pers."))
            return f'''      <div class="review-card reveal-el">
        <div class="review-card__stars" aria-label="5/5">★★★★★</div>
        <p class="review-card__text">{e(g("rc__text"))}</p>
        <p class="review-card__name">{e(n)}</p>
        <p class="review-card__meta">{TIPO[chip[0]][l]} · {p} · {date}</p>
      </div>'''
    raise SystemExit("reseña no encontrada: " + key)

def build(k, l):
    t = T[k][l]; walk = KIND[k] == "walk"
    base = "bar-cocteles-eixample" if walk else "privatizar-local-fiesta-barcelona"
    s = (R / f"{base}{sfx(l)}.html").read_text()
    url = D + SLUG[k] + sfx(l)
    biz, faq, bc = ld(s)
    qa = [(q["name"], q["acceptedAnswer"]["text"]) for q in faq["mainEntity"]]
    qs = t["faq"] + [qa[i] for i in SHARED[k]]
    img = D + "assets/photos/" + IMG[k]
    biz["url"] = D if l == "es" else D + l
    biz["image"] = img
    faq["mainEntity"] = [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in qs]
    bc["itemListElement"][1].update(name=NAME[k][l], item=url)
    # cabecera
    s = s.replace(base, SLUG[k])
    s = sub1(r"<title>.*?</title>", f"<title>{e(t['title'])}</title>", s)
    for a, v in [('name="description"', t["desc"]), ('property="og:title"', t["title"]), ('property="og:description"', t["desc"]), ('property="og:image"', img)]:
        s = sub1(r'<meta %s content="[^"]*">' % a, f'<meta {a} content="{html.escape(v)}">', s)
    it = iter([biz, faq, bc])
    s = re.sub(r'(?s)(<script type="application/ld\+json">).*?(</script>)', lambda m: m.group(1) + "\n" + json.dumps(next(it), ensure_ascii=False, indent=2) + "\n" + m.group(2), s)
    # cuerpo
    s = sub1(r'(?<=<div class="lp-hero__bg">\n).*?>', f'    <img src="{P}{IMG[k]}" alt="{html.escape(t["alt"])}" width="1620" height="1080">', s)
    s = sub1(r'(?<=<span class="lp-hero__label">).*?(?=</span>)', e(t["label"]), s)
    s = sub1(r'(?<=<h1 class="lp-hero__title">).*?(?=</h1>)', t["h1"], s)
    s = sub1(r'(?<=<p class="lp-hero__sub">).*?(?=</p>)', e(t["sub"]), s)
    usp = "\n".join(f'''      <div class="usp__item reveal-el">
        <div class="usp__icon">{a}</div>
        <h3 class="usp__title">{e(b)}</h3>
        <p class="usp__desc">{e(c)}</p>
      </div>''' for a, b, c in t["usp"])
    out = [f'<section class="section" id="ventajas">\n  <div class="container">\n    <div class="usp__grid">\n{usp}\n    </div>\n  </div>\n</section>']
    prose = "\n".join(f"      <h2>{e(h)}</h2>\n      <p>{p}</p>" for h, p in t["text"])
    out.append(f'<section class="section" id="detalle">\n  <div class="container">\n    <div class="seo-text reveal-el" style="padding:0">\n{prose}\n    </div>\n  </div>\n</section>')
    out.append(section(s, "carta" if walk else "espacios"))
    revs = "\n".join(review(r, l) for r in REV[k])
    out.append(f'''<section class="section" id="resenas">
  <div class="container">
    <span class="section__label reveal-el">{UI["rev_l"][l]}</span>
    <h2 class="section__title reveal-el">{UI["rev_h"][l]}</h2>
    <p class="section__subtitle reveal-el">{UI["rev_s"][l]}</p>
    <div class="reviews__row" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr))">
{revs}
    </div>
    <p style="margin-top:var(--space-6)"><a href="/resenas" style="color:var(--color-gold)">{UI["rev_a"][l]} →</a></p>
  </div>
</section>''')
    f = section(s, "faq")
    items = "\n".join(f'''      <div class="faq__item">
        <button class="faq__question" aria-expanded="false">{e(a)}</button>
        <div class="faq__answer"><p>{e(b)}</p></div>
      </div>''' for a, b in qs)
    f = sub1(r'(?<=<div class="faq__list">\n).*(?=\n    </div>\n  </div>\n</section>)', items, f)
    out.append(f)
    others = [x for x in SLUG if x != k]
    links = " · ".join([f'<a href="/{SLUG[x]}{sfx(l)}" style="color:var(--color-gold)">{e(NAME[x][l])}</a>' for x in others]
        + [f'<a href="/privatizar-local-fiesta-barcelona{sfx(l)}" style="color:var(--color-gold)">{NAME["priv"][l]}</a>'])
    out.append(f'<section class="section" id="mas">\n  <div class="container">\n    <h2 class="section__title">{UI["more"][l]}</h2>\n    <p style="line-height:2.2">{links}</p>\n  </div>\n</section>')
    out.append(section(s, "contact")); out.append(section(s, "ubicacion"))
    s = sub1(r'(?<=<main id="main">\n).*?(?=\n</main>)', "\n\n".join(out), s)
    s = s.replace("</head>", "<style>@media (max-width:768px){.lp-hero__content{padding-top:96px}}</style>\n</head>", 1)
    if k == "empresa": s = s.replace("/reservar?type=priv-ic", "/reservar?type=empresa").replace(f"/reservar{sfx(l)}?type=priv-ic", f"/reservar{sfx(l)}?type=empresa")
    (R / f"{SLUG[k]}{sfx(l)}.html").write_text(s)

for k in SLUG:
    for l in LG: build(k, l)

# enlaces entre las páginas nuevas; ninguna otra página del sitio las enlaza (decisión del propietario)
for l in LG:
    col = f'''        <div class="footer__col" data-planes>
          <h4>{UI["plans"][l]}</h4>
''' + "".join(f'          <a href="/{SLUG[k]}{sfx(l)}">{e(NAME[k][l])}</a>\n' for k in SLUG) + f'          <a href="/privatizar-local-fiesta-barcelona{sfx(l)}">{NAME["priv"][l]}</a>\n        </div>\n'
    for f in ["index" if l == "es" else l, "eventos" + sfx(l), "bar-cocteles-eixample" + sfx(l), "privatizar-local-fiesta-barcelona" + sfx(l)] + [SLUG[k] + sfx(l) for k in SLUG]:
        p = R / f"{f}.html"; s = p.read_text()
        s = re.sub(r'(?s)        <div class="footer__col" data-planes>.*?</div>\n', "", s)
        if f not in [SLUG[k] + sfx(l) for k in SLUG]:
            p.write_text(s); continue
        i = s.rfind('<div class="footer__col">'); assert i > 0, f
        i = s.rfind("\n", 0, i) + 1
        p.write_text(s[:i] + col + s[i:])

# sitemap
p = R / "sitemap.xml"; s = p.read_text()
s = re.sub(r"(?s)  <!-- INTENCIONES -->.*?<!-- /INTENCIONES -->\n", "", s)
u = "".join(f'''  <url>
    <loc>{D}{SLUG[k]}{sfx(l)}</loc>
''' + "".join(f'    <xhtml:link rel="alternate" hreflang="{m}" href="{D}{SLUG[k]}{sfx(m) if m != "x-default" else ""}"/>\n' for m in LG + ["x-default"])
 + f"    <lastmod>{datetime.date.today()}</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>0.8</priority>\n  </url>\n" for k in SLUG for l in LG)
p.write_text(s.replace("</urlset>", "  <!-- INTENCIONES -->\n" + u + "  <!-- /INTENCIONES -->\n</urlset>"))
