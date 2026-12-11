import json, os, re, uuid
from pathlib import Path
import requests
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
DATA_FILE = Path(__file__).with_name("servers.json")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "CHANGE_THIS_ADMIN_PASSWORD")
DEFAULT_SERVERS = [{"id":"lumen","name":"LumenSMP","address":"lumensmp.pocketmc.net","edition":"java"}]

def load_servers():
    if not DATA_FILE.exists():
        save_servers(DEFAULT_SERVERS)
        return DEFAULT_SERVERS.copy()
    try:
        data=json.loads(DATA_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data,list) else DEFAULT_SERVERS.copy()
    except (OSError,json.JSONDecodeError):
        return DEFAULT_SERVERS.copy()

def save_servers(data):
    DATA_FILE.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")

def admin_ok(value):
    return ADMIN_PASSWORD not in ("","CHANGE_THIS_ADMIN_PASSWORD") and value == ADMIN_PASSWORD

def valid_address(a):
    return isinstance(a,str) and 1<=len(a)<=120 and not any(c.isspace() for c in a) and "/" not in a and "://" not in a and bool(re.fullmatch(r"[A-Za-z0-9._:\\-\\[\\]]+",a))

def get_status(s):
    edition="bedrock/3" if s.get("edition")=="bedrock" else "3"
    try:
        r=requests.get(f"https://api.mcsrvstat.us/{edition}/{s['address']}",timeout=8,headers={"User-Agent":"BlockPulse/1.0"})
        r.raise_for_status(); d=r.json()
        return {"online":bool(d.get("online")),"players":d.get("players",{}),"version":d.get("version","Неизвестно"),"motd":d.get("motd",{}),"port":d.get("port","—"),"icon":d.get("icon","")}
    except (requests.RequestException,ValueError):
        return {"online":False,"error":True}

@app.get("/")
def index(): return render_template("index.html")
@app.get("/health")
def health(): return {"ok":True,"service":"BlockPulse"}
@app.get("/api/servers")
def list_servers(): return jsonify(load_servers())
@app.post("/api/servers")
def add_server():
    p=request.get_json(silent=True) or {}
    if not admin_ok(p.get("admin_password","")): return jsonify(error="Неверный пароль администратора или пароль не настроен."),403
    name=str(p.get("name","")).strip(); address=str(p.get("address","")).strip(); edition=p.get("edition","java")
    if not 1<=len(name)<=32: return jsonify(error="Название: от 1 до 32 символов."),400
    if not valid_address(address): return jsonify(error="Проверь IP-адрес или домен."),400
    if edition not in ("java","bedrock"): return jsonify(error="Неизвестное издание."),400
    servers=load_servers()
    if any(s["address"].lower()==address.lower() and s.get("edition")==edition for s in servers): return jsonify(error="Сервер уже добавлен."),409
    server={"id":str(uuid.uuid4()),"name":name,"address":address,"edition":edition}; servers.append(server); save_servers(servers)
    return jsonify(server),201
@app.delete("/api/servers/<server_id>")
def delete_server(server_id):
    if not admin_ok(request.headers.get("X-Admin-Password","")): return jsonify(error="Неверный пароль администратора или пароль не настроен."),403
    servers=load_servers(); updated=[s for s in servers if s["id"]!=server_id]
    if len(updated)==len(servers): return jsonify(error="Сервер не найден."),404
    save_servers(updated); return jsonify(ok=True)
@app.get("/api/status")
def status(): return jsonify({s["id"]:get_status(s) for s in load_servers()})

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.getenv("PORT","5000")),debug=False)
