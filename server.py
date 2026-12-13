import os, time, ipaddress, re
import requests
from flask import Flask, request, send_from_directory, jsonify

app = Flask(__name__)

# ВСТАВЬ СВОИ ДАННЫЕ
TG_TOKEN   = "9285539992:AAFX8drsen0uDRcFvLDlOW3UB5kRUZqi6CY"
TG_CHAT_ID = "8411919998"
TG_API     = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"

BOT_UA = re.compile(r"(bot|crawler|spider|headless|phantom|slurp|bingpreview|curl|wget|python-requests)", re.I)

def get_ip():
    xff = request.headers.get("X-Forwarded-For","")
    if xff: return xff.split(",")[0].strip()
    return request.remote_addr or ""

def validate(d, ip):
    r = []
    if not ip: r.append("нет IP")
    
    ua = (d.get("ua") or "").lower()
    if not ua: r.append("пустой User-Agent")
    elif BOT_UA.search(ua): r.append("UA бота")
    
    if not d.get("canvas"): r.append("нет canvas")
    if not d.get("audio"):  r.append("нет audio")
    if not d.get("stage1Clicked"): r.append("не нажата кнопка")
    if not d.get("captchaClicked"): r.append("не пройдена капча")
    if (d.get("mouseMoves") or 0) < 3: r.append("нет движения мыши")
    
    # Проверяем, сохранил ли браузер нашу куку
    if not d.get("sessionId") or d.get("sessionId") == "Нет куки":
        r.append("куки отклонены или не сохранены")
    
    return (len(r) == 0), r

def esc(s): return (str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;"))

def fmt(d, ip, ok, reasons):
    sc = d.get("screen") or {}; wg = d.get("webgl") or {}
    lines = [
        f"<b>{'✅ ВАЛИДНО' if ok else '⚠️ ПОДОЗРИТЕЛЬНО'}</b>",
        f"<b>ID сессии (Cookie):</b> <code>{esc(d.get('sessionId'))}</code>",
        f"<b>IP:</b> <code>{esc(ip or '—')}</code>",
        f"<b>Локальный IP (WebRTC):</b> <code>{esc(', '.join(d.get('webrtcLocal') or []) or '—')}</code>",
        f"<b>Время:</b> {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime((d.get('ts') or 0)/1000))}",
        "",
        f"<b>UA:</b> <code>{esc((d.get('ua') or '—')[:150])}</code>",
        f"<b>Язык:</b> {esc(d.get('lang'))}",
        f"<b>ОС/Экран:</b> {esc(d.get('platform'))} / {sc.get('w','—')}x{sc.get('h','—')} @{sc.get('pr','—')}",
        f"<b>Таймзона:</b> {esc(d.get('tz'))}",
        f"<b>Ядра / RAM:</b> {d.get('cores','—')} / {d.get('mem','—')}",
        f"<b>WebGL (Видеокарта):</b> {esc(wg.get('unmaskedRenderer') or wg.get('renderer') or '—')}",
        "",
        f"<b>Canvas:</b> <code>{esc((d.get('canvas') or '—')[:50])}</code>",
        f"<b>Audio:</b> <code>{esc(d.get('audio'))}</code>",
        f"<b>Мышь:</b> {d.get('mouseMoves',0)} движений",
        f"<b>Время на сайте:</b> {d.get('timeOnPage',0)} мс",
    ]
    if reasons: lines += ["", "<b>Причины:</b> " + esc("; ".join(reasons))]
    return "\n".join(lines)

@app.post("/collect")
def collect():
    ip = get_ip()
    d = request.get_json(force=True, silent=True) or {}
    
    # Сервер принудительно проверяет наличие куки
    cookie_sess = request.cookies.get("v_session", "Нет куки")
    d["sessionId"] = cookie_sess
    
    ok, reasons = validate(d, ip)
    text = fmt(d, ip, ok, reasons)
    if len(text) > 4000: text = text[:3990] + "\n…"
    
    try:
        requests.post(TG_API, json={"chat_id":TG_CHAT_ID,"text":text,
            "parse_mode":"HTML","disable_web_page_preview":True}, timeout=8)
    except Exception as e: 
        print("Ошибка ТГ:", e)
        
    return jsonify(ok=ok, reasons=reasons)

@app.get("/")
def index(): return send_from_directory(".", "index.html")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)