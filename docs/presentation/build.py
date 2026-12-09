"""Build index.html (standalone slideshow) from src/deck.json + src/slides/*.html.
Usage: python docs/presentation/build.py"""
import json, re, pathlib
here = pathlib.Path(__file__).parent
src = here / "src"
deck = json.loads((src / "deck.json").read_text(encoding="utf-8"))
css = (src / "deck.css").read_text(encoding="utf-8")

def ic(body):
    return ('<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            'stroke-linecap="round" stroke-linejoin="round">' + body + '</svg>')
ICONS = {
 "Search": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
 "Activity": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
 "Lightning": '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
 "Code": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
 "Play": '<polygon points="5 3 19 12 5 21 5 3"/>',
 "Tool": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
 "Settings": '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/>',
 "CheckCircle": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
 "Warning": '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
 "Globe": '<circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
 "Clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
 "Lock": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
 "ThumbsUp": '<path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"/>',
}
def fix(h):
    h = re.sub(r'<x-icon class="ico" name="(\w+)"></x-icon>', lambda m: ic(ICONS[m.group(1)]), h)
    h = re.sub(r'<x-shape kind="arrow-right"[^>]*></x-shape>',
               '<svg width="100" height="50" viewBox="0 0 100 50"><polygon points="0,15 60,15 60,0 100,25 60,50 60,35 0,35" fill="#5A6470"/></svg>', h)
    assert "<x-" not in h, "unhandled custom element"
    return h

slides = "\n".join(fix((src / "slides" / f"{i}.html").read_text(encoding="utf-8")) for i in deck["order"])
font = deck["faces"]["noto-sans-thai"]["href"]
page = f'''<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{deck["title"]}</title>
<link rel="stylesheet" href="{font}">
<style>
{css}
html,body{{margin:0;height:100%;background:#000;overflow:hidden}}
#stage{{position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:0 0}}
#stage section{{position:absolute;left:0;top:0;width:1920px;height:1080px;box-sizing:border-box;overflow:hidden;visibility:hidden}}
#stage section.on{{visibility:visible}}
section aside{{display:none}}
.ico{{width:72px;height:72px;flex:none}}
#hint{{position:fixed;right:12px;bottom:8px;font:14px sans-serif;color:#889;opacity:.7}}
@media print{{
 @page{{size:1920px 1080px;margin:0}}
 html,body{{overflow:visible;height:auto;background:none}}
 #stage{{position:static;transform:none!important;height:auto}}
 #stage section{{position:relative;visibility:visible;break-after:page}}
 #hint{{display:none}}
}}
</style></head><body>
<div id="stage">
{slides}
</div>
<div id="hint">← → เปลี่ยนหน้า · F เต็มจอ</div>
<script>
const S=[...document.querySelectorAll('#stage section')],st=document.getElementById('stage');
let i=Math.max(0,Math.min(S.length-1,(parseInt(location.hash.slice(1))||1)-1));
function fit(){{const k=Math.min(innerWidth/1920,innerHeight/1080);
 st.style.transform=`translate(${{(innerWidth-1920*k)/2}}px,${{(innerHeight-1080*k)/2}}px) scale(${{k}})`}}
function show(n){{i=Math.max(0,Math.min(S.length-1,n));S.forEach((s,j)=>s.classList.toggle('on',j===i));history.replaceState(null,'','#'+(i+1))}}
addEventListener('resize',fit);
addEventListener('keydown',e=>{{
 if(['ArrowRight','PageDown',' ','Enter'].includes(e.key))show(i+1);
 else if(['ArrowLeft','PageUp','Backspace'].includes(e.key))show(i-1);
 else if(e.key==='Home')show(0);else if(e.key==='End')show(S.length-1);
 else if(e.key==='f'||e.key==='F'){{document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()}}}});
addEventListener('click',e=>show(e.clientX>innerWidth/2?i+1:i-1));
fit();show(i);
</script></body></html>'''
(here / "index.html").write_text(page, encoding="utf-8")
print("built", len(deck["order"]), "slides")
