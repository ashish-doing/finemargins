"""A0 portrait poster from results.json and the figures.  usage: python poster.py"""
import json, pathlib
from playwright.sync_api import sync_playwright
R=json.load(open("results.json")); d=pathlib.Path(".").resolve()
g,mh,A,B=R["gap"],R["mh"],R["A"],R["B"]
LOGO='<img src="statsbomb_logo.png" style="width:110mm;margin-bottom:4mm">' if (d/"statsbomb_logo.png").exists() else ""
html=f"""<!doctype html><meta charset="utf-8"><style>
@page{{size:841mm 1189mm;margin:0}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:841mm;height:1189mm;font-family:'Liberation Sans',Arial,sans-serif;color:#1b1f24;background:#fff;display:flex;flex-direction:column;font-size:34pt;line-height:1.36;-webkit-print-color-adjust:exact}}
header{{background:#1f3a5f;color:#fff;padding:26mm 30mm 20mm}}
h1{{font-size:80pt;line-height:1.08}} header p{{font-size:32pt;margin-top:7mm;color:#dbe4ef}}
.take{{background:#fbedec;border-bottom:3mm solid #b3261e;padding:12mm 30mm;font-size:39pt;line-height:1.28}}
.nums{{display:grid;grid-template-columns:repeat(4,1fr);gap:10mm;padding:13mm 30mm 3mm}}
.nums div{{border-top:2.5mm solid #1f3a5f;padding-top:5mm;font-size:28pt}} .nums b{{display:block;font-size:66pt;color:#1f3a5f;line-height:1.1}}
main{{flex:1;display:grid;grid-template-columns:1fr 1fr;column-gap:22mm;padding:8mm 30mm 0;min-height:0}}
section{{margin-bottom:11mm}} h2{{font-size:47pt;color:#1f3a5f;border-bottom:1.2mm solid #1f3a5f;margin-bottom:5mm;padding-bottom:2mm}}
p{{margin-bottom:4mm}} ul{{padding-left:11mm}} li{{margin-bottom:3mm}} img{{width:100%;display:block;margin:2mm 0}}
.cap{{font-size:28pt;color:#4a525c}}
table{{width:100%;border-collapse:collapse;font-size:31pt}} td,th{{border-bottom:.5mm solid #cbd3dd;padding:3mm 2mm;text-align:left;vertical-align:top}} th{{color:#1f3a5f}}
footer{{background:#eef1f5;padding:10mm 30mm;font-size:27pt}}
</style>
<header><h1>Pressure gaps and individual predictability</h1>
<p>Evidence from World Cup penalty and shot data &nbsp;|&nbsp; Ashish Kumar &nbsp;|&nbsp; Indian Institute of Information Technology Guwahati</p></header>
<div class="take">Shootout penalties went in less often than in-game penalties, but the gap is <b>not statistically conclusive</b>, pressure context <b>cannot tell who will miss</b>, and <b>no mechanism is established</b>.</div>
<div class="nums">
<div><b>−9.6 pts</b>shootout vs in-game conversion<br>95% CI −21.7 to +3.5</div>
<div><b>{A['auc']:.3f}</b>AUC predicting single penalties<br>(0.5 = chance)</div>
<div><b>{R['ceiling']:.3f}</b>best AUC a shootout yes/no flag can reach</div>
<div><b>{mh['OR']:.2f}</b>knockout vs group odds ratio at matched xG<br>95% CI {mh['ci'][0]:.2f} to {mh['ci'][1]:.2f}</div></div>
<main><div>
<section><h2>Questions</h2><ul>
<li><b>H1.</b> Are shootout penalties converted less often than in-game ones?</li>
<li><b>H2.</b> Can pressure context predict which individual penalty fails?</li>
<li><b>H3.</b> At similar shot difficulty, does late-game pressure change conversion?</li></ul></section>
<section><h2>Data and method</h2>
<p>StatsBomb Open Data: 2018 and 2022 men's World Cups, 2023 Women's World Cup. 192 matches.</p>
<p><b>202 penalties</b> (123 shootout, 79 in-game). Model A: logistic regression on context only.</p>
<p><b>1,228 late shots</b> (non-penalty, minute 75 on). Model B: xG + context, compared with xG alone. Matched comparison within xG quartiles.</p>
<p>Every penalty has the same xG (0.7835), so the mechanism can only be tested on open-play shots.</p></section>
<section><h2>1. A modest, uncertain gap</h2><img src="fig_conversion.svg">
<p class="cap">Same direction in all three tournaments (interaction p = .997). Fisher p = .16. 95% Wilson intervals.</p></section>
<section><h2>2. No individual prediction</h2><img src="fig_auc.svg">
<p class="cap">Model B vs xG alone: likelihood-ratio p = .32; only 4% of 200 data splits give p &lt; .05.</p></section>
</div><div>
<section><h2>3. No detectable conversion effect</h2><img src="fig_xg_bins.svg">
<p class="cap">CMH p = .51. The interval still allows odds 47% lower or 36% higher in knockout matches.</p>
<p class="cap">Selection is not confirmed either: mean xG 0.082 (knockout) vs 0.094 (group), p = .56.</p></section>
<section><h2>4. Inside penalties (exploratory)</h2><img src="fig_goalmouth.svg">
<table><tr><th></th><th>Shootout</th><th>In-game</th><th>p</th></tr>
<tr><td>Central placement</td><td>20/123 (16.3%)</td><td>9/79 (11.4%)</td><td>.41</td></tr>
<tr><td>Misses off target or post</td><td>16/43 (37.2%)</td><td>6/20 (30.0%)</td><td>.78</td></tr></table></section>
<section><h2>What this does and does not show</h2>
<table><tr><th>Supported</th><th>Not supported</th></tr>
<tr><td>A group gap alone does not explain one miss</td><td>"Players choke" as an established cause</td></tr>
<tr><td>These context variables add no detectable value to xG</td><td>"Conversion effect ruled out"</td></tr>
<tr><td>Small effects remain possible</td><td>"Pressure works through shot selection"</td></tr></table></section>
<section><h2>Limits and next step</h2><ul>
<li>Mechanism test uses open-play shots, not penalties.</li>
<li>Small samples; repeated players and teams not modelled.</li>
<li>Knockout stage is a coarse stand-in for pressure.</li>
<li>Next: more shootouts (about 355 per group to detect this gap), taker and goalkeeper effects, intended target.</li></ul></section>
</div></main>
<footer>{LOGO}<b>Data: StatsBomb Open Data.</b> Code: github.com/ashish-doing/finemargins (research/paper). Preprint, not peer-reviewed, December 2026.</footer>"""
(d/"poster.html").write_text(html,encoding="utf-8")
with sync_playwright() as pw:
    b=pw.chromium.launch(); page=b.new_page(viewport={"width":3179,"height":4494})
    page.goto((d/"poster.html").as_uri()); page.wait_for_load_state("networkidle")
    print("overflow px:",page.evaluate("""()=>{const f=document.querySelector('footer').getBoundingClientRect();
      const m=Math.max(...[...document.querySelectorAll('main section')].map(e=>e.getBoundingClientRect().bottom));
      return {body:document.body.scrollHeight-document.body.clientHeight, gap_above_footer:f.top-m}}"""))
    page.pdf(path="poster.pdf",width="841mm",height="1189mm",print_background=True); b.close()
