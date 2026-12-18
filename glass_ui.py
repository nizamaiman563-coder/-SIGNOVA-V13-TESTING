"""Lightweight client-side artwork. No scripts, external media or network calls."""
from functools import lru_cache

import base64

def embed(svg,css_class):
    src=base64.b64encode(svg.encode()).decode('ascii')
    return f'<img class="{css_class}" alt="" aria-hidden="true" src="data:image/svg+xml;base64,{src}">'

def icon(kind):
    paths={
      'road':'<path d="M4 20 9 4m11 16L15 4M12 5v2m0 4v2m0 4v3"/>',
      'survey':'<rect x="5" y="4.5" width="14" height="17" rx="3"/><rect fill="#f2ebff" x="9" y="2" width="6" height="5" rx="1.5"/><path d="m8.5 14 2.3 2.2 4.8-5"/>',
      'lock':'<rect x="4.5" y="10" width="15" height="11" rx="3"/><path d="M8 10V7a4 4 0 0 1 8 0v3m-4 5v2"/>',
    }
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths[kind]}</svg>'

    color={'road':'#ffffff','survey':'#6940c4','lock':'#126e6b'}[kind]
    return embed(svg.replace('currentColor',color),'sv-glyph')

@lru_cache(maxsize=2)
def skyline(active):
    elements=['''<svg class="sv-city" aria-hidden="true" viewBox="0 0 640 320" xmlns="http://www.w3.org/2000/svg">
    <defs>
    <linearGradient id="sky15" x2="0" y2="1"><stop stop-color="#b9bbfc"/><stop offset=".58" stop-color="#ffdae5"/><stop offset="1" stop-color="#ffecdf"/></linearGradient>
    <linearGradient id="sun15" x2="0" y2="1"><stop stop-color="#fffce2"/><stop offset="1" stop-color="#ffc898"/></linearGradient>
    <linearGradient id="land15" x2="0" y2=".8"><stop stop-color="#9587d6"/><stop offset="1" stop-color="#675da9"/></linearGradient>
    <linearGradient id="fade15"><stop stop-color="white" stop-opacity="0"/><stop offset=".36" stop-color="white"/></linearGradient>
    <mask id="mask15"><rect width="640" height="320" fill="url(#fade15)"/></mask>
    <pattern id="win15" width="7" height="9" patternUnits="userSpaceOnUse"><rect width="3" height="4" fill="#fff2e7" opacity=".45"/></pattern>
    </defs>
    <g mask="url(#mask15)"><rect width="640" height="320" fill="url(#sky15)"/>
    <circle cx="446" cy="129" r="116" fill="#ffecd5" opacity=".26"/><circle cx="446" cy="129" r="91" fill="#fff6d8" opacity=".33"/><circle cx="446" cy="129" r="68" fill="url(#sun15)"/>
    <g class="sv-cloud" fill="#fff" opacity=".5"><path d="M112 89q5-13 28-10 16-33 51-4 20-6 30 8l48 6Z M480 57h142l-26-5q-6-17-28-9-32-33-55 7Z M318 115h118q-16-5-33-5-28-21-51 0Z"/></g>
    <path d="M380 45q6-1 10 5 2-7 10-9m16-14q4 0 7 4 3-5 7-5m-22 32q4-1 8 3 2-5 6-5" stroke="#7561a1" stroke-width="2" fill="none" stroke-linecap="round"/>
    <path d="M0 205Q101 93 213 157T429 162Q536 92 640 132V320H0Z" fill="#c9aee4"/>
    <path d="M0 221Q85 124 250 185T500 161Q575 115 640 148V320H0Z" fill="#b4a1db"/>''']
    for i,(x,w,h) in enumerate([(122,32,53),(160,35,71),(193,28,49),(229,23,81),(257,38,58),(283,31,80),(312,25,60),(346,31,44),(381,29,69),(415,34,41),(455,19,52),(468,27,69),(500,39,42),(540,29,91),(574,22,65),(594,40,89),(630,22,54)]):
        elements.append(f'<g transform="translate({x} {216-h})"><rect width="{w}" height="{h}" fill="{["#a396d7","#9789ce","#b2a4de"][i%3]}"/><rect x="5" y="5" width="{w-8}" height="{h-5}" fill="url(#win15)"/></g>')
    elements.append('''<path d="M303 127h50v8h-50zM303 135l12 20v-4l-8-16m42 0-12 20v-4l8-16" fill="#7b6ab9"/>''')
    for x in (303,352):
        elements.append(f'<g transform="translate({x} 0)"><path d="M-19 211V142h3V98h4V78h4V63h4V49h3V20H1V49H4V63H8V78H12V98H16V142H19V211Z" fill="#7064ae"/><path d="M-6 74H3V210H-6Z" fill="#bcb8f0"/>')
        for y in range(65,209,5):
            w=9 if y<78 else 13 if y<99 else 17 if y<142 else 20
            elements.append(f'<path d="M-{w} {y}h{2*w}" stroke="#e4defd" stroke-width="1.6" opacity=".77"/>')
        elements.append('</g>')
    elements.append('''<g fill="#8376bf"><path d="M516 206l3-87h6l3 87ZM521 86V42h2v44Z"/><path d="M508 94h28l-5 17-6 9h-6l-6-9Z"/><rect x="505" y="91" width="34" height="7" rx="3"/><path d="M512 91l5-8h10l6 8Z"/></g><path d="M510 101h24m-22 4h20" stroke="#efdcfa" stroke-width="2"/>
    <path d="M0 214Q102 155 246 205T510 195Q580 169 640 187V320H0Z" fill="#9994ce"/>
    <path d="M0 218Q137 182 296 216T640 213V320H0Z" fill="url(#land15)"/>
    <g stroke="#645895" stroke-width="2.3" fill="none"><path d="M189 252v-55q0-9 9-9h10m195 64v-62q0-9 9-9h10m169 71v-72q0-9 9-9h10"/></g>
    <path d="M198 188h10m204-7h10m178-10h10" stroke="#fff3b8" stroke-width="4" stroke-linecap="round"/>
    <path d="M0 252H640v16H0Z" fill="#594889"/><path d="M0 250H640" stroke="#eee8ff" stroke-width="5"/>
    <path d="M150 266h49l-14 12v42h-18v-42zm180 0h49l-14 12v42h-18v-42zm180 0h49l-14 12v42h-18v-42z" fill="#534384"/>''')
    for n,(color,delay) in enumerate([('#ff937f',-4),('#64daca',-9),('#fff7e9',-12)]):
        elements.append(f'''<g class="sv-drive" style="animation-delay:{delay}s;animation-duration:15s"><path d="M0 241v-7q0-5 8-6l9-10h21q5 0 15 12l11 2q5 1 5 7v4H0Z" fill="{color}"/><path d="M11 229l8-8h9v8zm21 0v-8h7l9 8Z" fill="#493d7a"/><rect x="62" y="235" width="7" height="4" rx="2" fill="#fff4bd"/><rect y="233" width="5" height="4" rx="1" fill="#c23f5f"/><path d="M0 243h68" stroke="#3b3468" stroke-width="2"/><g fill="#393361" stroke="#393361"><circle cx="14" cy="243" r="6"/><circle cx="54" cy="243" r="6"/></g><g fill="#ddd4ff"><circle cx="14" cy="243" r="2.5"/><circle cx="54" cy="243" r="2.5"/></g></g>''')
    elements.append('''<path d="M0 275Q162 254 301 295T640 266V321H0Z" fill="#756bb5"/><path d="M130 320Q251 265 392 302T640 281V321Z" fill="#514583"/>''')
    for x,y,r in [(244,293,13),(268,304,18),(454,314,17),(586,281,18),(610,269,26),(639,280,14)]:
        elements.append(f'<ellipse cx="{x}" cy="{y-13}" rx="{r}" ry="{r*1.54}" fill="#4f558c"/><path d="M{x} {y-20}v50" stroke="#403967" stroke-width="3"/>')
    elements.append('</g></svg>')
    css="""<style>.sv-drive{animation:drive 15s linear infinite}.sv-cloud{animation:clouds 23s ease-in-out infinite alternate}
    @keyframes drive{from{transform:translateX(-75px)}to{transform:translateX(650px)}}
    @keyframes clouds{from{transform:translateX(-28px)}to{transform:translateX(26px)}}
    @media(prefers-reduced-motion:reduce){.sv-drive,.sv-cloud{animation-play-state:paused}}"""
    if not active:css+='.sv-drive,.sv-cloud{animation-play-state:paused}'
    return embed(''.join(elements).replace('<defs>',css+'</style><defs>'),'sv-city '+('sv-motion' if active else 'sv-static'))

def intro(active):
    return f"""<div class="sv-cover">{skyline(True)}{skyline(False)}<div class="sv-title"><div class="sv-brand"><span>{icon('road')}</span>SIGNOVA <small>V15.1</small></div><h1>Better signs.<br><em>Safer journeys.</em></h1><div class="sv-lead">Traffic sign comprehension through ergonomic design</div><div class="sv-ms">Kajian kefahaman papan tanda trafik melalui reka bentuk ergonomik</div></div></div>"""

def portal(kind,title,subtitle,desc,bm):
    return f'<div class="sv-panel {kind}"><div class="sv-row"><span>{icon(kind)}</span><div><h2>{title}</h2><div class="sv-ms">{subtitle}</div></div></div><div class="sv-desc">{desc}</div><div class="sv-ms">{bm}</div></div>'

def styles(active):
    return """<style>
.stApp{background:linear-gradient(123deg,#e2dafa,#f5eeff 46%,#e6e6ff);isolation:isolate}
.stApp:before,.stApp:after{content:"";position:fixed;pointer-events:none;z-index:-1;inset:-15%;will-change:transform}
.stApp:before{background:radial-gradient(ellipse 38% 48% at 15% 38%,#b4a2fd94,transparent),radial-gradient(ellipse 43% 39% at 79% 27%,#ffbcd78c,transparent),radial-gradient(ellipse 32% 32% at 75% 86%,#9bece499,transparent);animation:sv-aurora 19s ease-in-out infinite alternate}
.stApp:after{background:repeating-radial-gradient(ellipse 67% 72% at 91% 115%,transparent 0 29px,#ffffff65 30px 31px,transparent 32px 47px);mask-image:linear-gradient(25deg,#0004,transparent 42%,#0007);animation:sv-aurora 24s ease-in-out infinite alternate-reverse}
[data-testid=stHeader]{background:transparent !important}
[data-testid=stSidebar]{background:linear-gradient(150deg,#f9f6fff5,#e7dffdca);backdrop-filter:blur(22px)}
.block-container{padding-top:3.8rem;padding-bottom:2rem;max-width:1190px}
.sv-cover,.hero,.st-key-participant,.st-key-research,.st-key-assessment,[data-testid=stForm],[data-testid=stMetric],[data-testid=stPlotlyChart]{
background:linear-gradient(125deg,#ffffffcc,#ffffff7d);border:1px solid #fffe;border-radius:28px;
box-shadow:inset 0 2px 1px #fffb,inset 0 -1px 0 #ffffff8a,0 16px 42px #493f8a12;backdrop-filter:blur(20px) saturate(130%);-webkit-backdrop-filter:blur(20px) saturate(130%)}
.st-key-participant,.st-key-research,.st-key-assessment{padding:26px 30px}
.st-key-assessment{background:#ffffffed;backdrop-filter:none}
[data-testid=stPlotlyChart]{padding:8px;overflow:hidden}
.sv-cover{position:relative;isolation:isolate;overflow:hidden;background:linear-gradient(115deg,#fffffff2,#f4edffcf 51%,#dfcefb88);margin-bottom:6px}
.sv-cover img.sv-city{position:absolute;height:100%;width:auto;max-width:none;right:0;top:0;z-index:-1;object-fit:contain;object-position:right bottom}.sv-glyph{width:26px;height:26px}
.sv-title{padding:30px 40px 36px;position:relative;width:60%}
.sv-brand,.sv-row{display:flex;align-items:center;gap:13px}
.sv-brand{font-size:17px;font-weight:850;color:#302256;letter-spacing:.145em}
.sv-brand span,.sv-row span{display:grid;place-items:center;width:39px;height:39px;background:linear-gradient(125deg,#9971fa,#5e3bc3);color:white;border-radius:13px;box-shadow:0 4px 10px #6038ab2c,inset 0 1px 1px #fffa}
.sv-brand small{font-size:11px;letter-spacing:.055em;font-weight:700;color:#694ca3;background:#eae1fc;border-radius:9px;padding:3px 8px}
.sv-title h1{font-family:inherit;letter-spacing:-.049em;font-size:clamp(43px,4.4vw,63px);line-height:1.01;font-weight:780;padding:0;margin:21px 0 16px;color:#282047}
.sv-title em{color:#6c45c7;font-style:normal}
.sv-lead,.sv-desc{font-size:16px;line-height:1.42;color:#393255;font-weight:520}
.sv-ms{font-size:14px;line-height:1.42;color:#5d567b;margin-top:4px}
.sv-row span{width:53px;height:53px;border-radius:17px;color:#6940c4;background:linear-gradient(140deg,#fcfaff,#dbccff);border:1px solid white;box-shadow:0 5px 13px #524a8515}
.lock .sv-row span{color:#126e6b;background:linear-gradient(140deg,#f3ffff,#b5efe4)}
.sv-row h2{margin:0;padding:0;color:#262046;font-size:24px;letter-spacing:-.035em;line-height:1.24;font-weight:750}
.sv-row .sv-ms{margin:0}
.sv-desc{margin-top:19px}
.sv-panel{padding-bottom:6px}
.stButton button,.stDownloadButton button{transition:box-shadow .2s,transform .2s;border-radius:15px;min-height:48px}
.stButton button[kind=primary],[data-testid=stFormSubmitButton] button[kind=primary]{background:linear-gradient(110deg,#7952dc,#603ac0)!important;box-shadow:0 5px 18px #53359c30,inset 0 1px 0 #ffffff57;border:1px solid #714cc6!important}
.st-key-research .stButton button{color:#38305a!important;background:#ffffffae!important;border:1px solid #bbb1db!important}
.stButton button:hover:not(:disabled){box-shadow:0 8px 22px #6146a830;transform:translateY(-2px)}
.stButton button:focus-visible{outline:3px solid #5f39b7;outline-offset:3px}
.sv-foot{color:#534d71;font-size:14px;line-height:1.5;padding:8px 2px}
.sv-drive{animation:sv-drive 15s linear infinite}
.sv-cloud{animation:sv-cloud 23s ease-in-out infinite alternate}
@keyframes sv-drive{from{transform:translateX(-75px)}to{transform:translateX(650px)}}
@keyframes sv-cloud{from{transform:translateX(-28px)}to{transform:translateX(26px)}}
@keyframes sv-aurora{from{transform:translate3d(-3%,-2%,0) scale(1.02)}to{transform:translate3d(4%,4%,0) scale(1.09)}}
@media(max-width:1200px){.sv-title{padding:26px;width:59%}.sv-cover img.sv-city{right:-40px}.sv-title .sv-ms,.sv-lead{max-width:90%}.sv-title h1{font-size:45px}.sv-cover:before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#f9f6ff 18%,#f9f6ffed 38%,transparent 72%)}}
@media(max-width:850px){.sv-title{width:65%}.sv-title h1{font-size:40px}.sv-cover img.sv-city{right:-90px}.sv-cover:before{background:linear-gradient(90deg,#f9f6ff 30%,#f9f6ffde 47%,transparent 85%)}.sv-row h2{font-size:20px}.st-key-participant,.st-key-research{padding:18px}.sv-row span{flex-shrink:0;width:43px;height:43px}}
@media(max-width:680px){.block-container{padding:3.6rem 14px 1.5rem}.sv-title{padding:19px 19px 0;width:100%}.sv-title h1{font-size:clamp(30px,8.8vw,42px);margin:12px 0}.sv-title .sv-ms,.sv-lead{max-width:100%}.sv-cover{padding-bottom:127px}.sv-cover img.sv-city{top:auto;bottom:0;width:100%;height:132px;right:0;object-fit:cover;object-position:right 70%;mask-image:linear-gradient(transparent,#000 26%)}.sv-cover:before{display:none}.sv-brand{font-size:14px}.sv-brand span{width:32px;height:32px}.sv-lead,.sv-desc{font-size:14px}.sv-ms{font-size:13px}.sv-desc{margin-top:12px}.sv-panel{padding-bottom:0}.sv-cover,.st-key-participant,.st-key-research,.st-key-assessment{border-radius:21px}.st-key-assessment{padding:14px}.stApp:after{display:none}.st-key-participant,.st-key-research{backdrop-filter:none;background:#ffffffbd}}
.sv-cover .sv-static{display:none}@media(prefers-reduced-motion:reduce){.sv-cover .sv-motion{display:none!important}.sv-cover .sv-static{display:block!important}.sv-drive,.sv-cloud,.stApp:before,.stApp:after{animation-play-state:paused!important}.stButton button{transition:none!important;transform:none!important}}
""" + ('' if active else '.sv-cover .sv-motion{display:none!important}.sv-cover .sv-static{display:block!important}.sv-drive,.sv-cloud,.stApp:before,.stApp:after{animation-play-state:paused!important}.stApp:before,.stApp:after{will-change:auto}.stButton button{transition:none!important;transform:none!important}') + '</style>'
