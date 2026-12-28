"""Two deliberately hand-authored mockups, not model-generated candidates."""
import json
from pathlib import Path
from html import escape
root=Path(__file__).parent
d=json.loads((root/"assets/content.json").read_text())
base='''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Agenda</title>
<style>*{box-sizing:border-box}body{margin:0;font:16px/1.5 system-ui;color:#263139}button{font:inherit;padding:.7rem 1.1rem;border:1px solid #334f4a;background:#e7f2ee;color:#173b35;border-radius:4px}h1,h2,p{margin:0}'''
def e(k):return escape(d[k])
def item(i):return f'<article><strong>{i["time"]}</strong><span>{escape(i["room"])}</span><small>{escape(i["status"])}</small></article>'
split=base+'''body{background:#f5f4ed;padding:48px}header{max-width:960px;margin:auto;border-bottom:1px solid #8d9e94;padding-bottom:24px;display:flex;justify-content:space-between;align-items:center}h1{font-size:38px;letter-spacing:-1px}header p{color:#4d6257}main{max-width:960px;margin:28px auto;display:grid;grid-template-columns:1fr 2fr;gap:48px}aside{padding:20px 0}aside h2{font-size:28px;line-height:1.25}aside button{margin-top:24px}section{border-top:2px solid #2b5b52}article{display:grid;grid-template-columns:100px 1fr auto;gap:12px;padding:26px 0;border-bottom:1px solid #b8c3b7;align-items:center}article strong{font-variant-numeric:tabular-nums;font-size:28px}small{color:#365650}footer{max-width:960px;margin:auto;text-align:right}</style>'''
split+=f'<header><div><h1>{e("title")}</h1><p>{e("date")}</p></div></header><main><aside><h2>{e("hint")}</h2><button>{e("action")}</button></aside><section>'+''.join(map(item,d["items"]))+f'</section></main><footer><button>{e("secondary")}</button></footer>'
bands=base+'''body{background:#f2f6f9;padding:48px}header{display:grid;max-width:960px;margin:auto;grid-template-columns:1fr auto;align-items:center;gap:18px}h1{font-size:36px;letter-spacing:-.6px}header p{color:#49606c}main{max-width:960px;margin:32px auto}h2{font-size:20px;margin-bottom:14px}.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}article{display:flex;flex-direction:column;border:1px solid #a6b4bf;background:white;min-height:200px;padding:24px;border-top:7px solid #315f83}article strong{font-size:36px;font-variant-numeric:tabular-nums}article span{font-size:21px;margin:18px 0}small{margin-top:auto;color:#324d5e}footer{text-align:right;margin-top:18px}button{color:#15394f;border-color:#315f83;background:#eaf4fc}</style>'''
bands+=f'<header><div><h1>{e("title")}</h1><p>{e("date")}</p></div><button>{e("action")}</button></header><main><h2>{e("hint")}</h2><div class="cards">'+''.join(map(item,d["items"]))+f'</div><footer><button>{e("secondary")}</button></footer></main>'
for name,content in (("split",split),("bands",bands)): (root/"specimens"/(name+".html")).write_text(content,encoding="utf8")
