"""ModelLedger: local-only registry for model revisions and research runs."""
import datetime
import hashlib
import json
import os
import re
import shutil
import secrets
import sqlite3
import subprocess
import sys
import time
import uuid
import webbrowser
from contextlib import closing
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

root = Path.home()
home = Path(os.getenv("MODELLEDGER_HOME", root / ".modelledger")).absolute()
database = home / "library.sqlite"
types = dict(zip("jproj slx mdl m sldasm sldprt slddrw step stp x_t opju opj dwg eprj2 py sldd mlx".split(),
                 "JMG SLX SLX MAT ASM PRT DRW CAD CAD CAD ORG ORG DWG EPR PY DIC MAT".split()))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fingerprint(path):
    main = digest(path)
    if path.suffix.lower() != ".jproj":
        return main, main, 1
    folder = path.with_suffix(".jfiles")
    if not folder.is_dir() or folder.is_symlink() or folder.is_junction():
        raise ValueError("缺少同名 .jfiles 实体目录")
    items = []
    for file in folder.rglob("*"):
        if file.is_symlink() or file.is_junction():
            raise ValueError("目录中含有链接，请先核实")
        if file.is_file():
            items.append((file.relative_to(folder).as_posix(), digest(file)))
    if not items:
        raise ValueError("工程配套目录为空")
    raw = json.dumps([main, sorted(items)], ensure_ascii=False).encode()
    return main, hashlib.sha256(raw).hexdigest(), len(items) + 1


def path_of(raw):
    value = raw.strip().strip('"')
    path = Path(value)
    if not path.is_absolute() or value.startswith(("//", "\\\\")) or ":" in value[2:]:
        raise ValueError("请输入本机绝对文件路径")
    path = path.resolve()
    if not path.is_file() or path.is_relative_to(home):
        raise ValueError("无效路径或文件不存在")
    return path


def pick(extra):
    if os.name != "nt":
        from tkinter import Tk, filedialog
        window = Tk()
        window.withdraw()
        try:
            return filedialog.askopenfilename()
        finally:
            window.destroy()
    from winpicker import choose
    return choose(root, [*types, *extra])


def view(db):
    items = {key: json.loads(value) for key, value in db.execute("SELECT key,value FROM items ORDER BY rowid")}
    history = [item for item in items.values() if "id" in item]
    current = {item["id"]: item for item in history}
    return dict(models=list(current.values()), history=history,
                runs=[item for item in items.values() if "run" in item],
                notes={key[5:]: item for key, item in items.items() if key.startswith("note:")},
                parameters=[], studies=[], software=items.get("software", {}),
                assets=[v for k,v in items.items() if k.startswith("file:")])


def put(db, key, item):
    db.execute("INSERT INTO items VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
               (key, json.dumps(item, ensure_ascii=False)))


def change(db, action, obj):
    key = obj.get("key", "")
    data = view(db)
    custom = data["software"]
    if action == "pick":
        return {"path": pick(custom)}
    if action == "software":
        label = obj["name"].strip()
        if not re.fullmatch(r"[\w .+#()-]{1,40}", label):
            raise ValueError("请检查软件名")
        for ext in re.split(r"[,，\s]+", obj["extensions"].strip().lower()):
            ext = ext.removeprefix(".")
            if not re.fullmatch("[a-z0-9_]{1,18}", ext) or ext in types or ext in custom:
                raise ValueError("无效或重复扩展名 " + ext)
            custom[ext] = label
        put(db, "software", custom)
        return {}
    if action == "asset":
        model = obj.get("model", "")
        if model and not any(m["id"]+"@"+m["version"] == model for m in data["history"]):
            raise ValueError("版本不存在")
        allowed = {r["run"] for r in data["runs"] if r["model"] == model}
        if not set(obj["runs"]) <= allowed:
            raise ValueError("运行与模型不匹配")
        fields = {k:obj.get(k,"").strip() for k in ("category","series","edition","description")}
        fields.update(model=model, runs=obj["runs"], pending=bool(obj.get("pending")))
        if key:
            item = next(a for a in data["assets"] if a["key"] == key)
            item.update(fields)
        else:
            source = path_of(obj["path"])
            if source.suffix.lower()[1:] not in "doc docx pdf wps tex txt md csv xls xlsx png jpg jpeg tif json mat".split() or source.is_reserved():
                raise ValueError("请选择文稿、数据或截图")
            uid = uuid.uuid4().hex
            key = "file:" + uid
            dest = home / "attachments" / uid / source.name
            dest.parent.mkdir(parents=True)
            with source.open("rb") as src, dest.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            h = digest(dest)
            if digest(source) != h:
                raise ValueError("复制期间原件变化")
            item = dict(fields, key=key, path=str(dest), sha256=h, name=source.name)
        put(db, key, item)
        return {}
    if key.startswith("file:") and action in ("verify","reveal"):
        item = next(a for a in data["assets"] if a["key"] == key)
        path = Path(item["path"])
        if not path.resolve().is_relative_to(home.resolve()) or digest(path) != item["sha256"]:
            raise ValueError("副本已改变")
        if action == "verify":
            return {"message":"校验一致"}
        return reveal(path)
    if action == "link":
        path = path_of(obj["path"])
        ext = path.suffix.lower()[1:]
        kind = types.get(ext, "USR" if ext in custom else None)
        if not kind:
            raise ValueError("不支持此文件格式")
        h, pkg, count = fingerprint(path)
        old = [m for m in view(db)["history"] if Path(m["path"]) == path]
        for m in old:
            if m["package"] == pkg:
                return {"key": m["id"] + "@" + m["version"], "exists": True}
        mid = old[-1]["id"] if old else kind + "-" + uuid.uuid4().hex[:12]
        version = "1.0." + str(len(old))
        key = mid + "@" + version
        put(db, key, dict(id=mid, software=custom.get(ext), version=version, sha256=h, package=pkg, files=count,
                           path=str(path), status="路径引用", linked=True, source="",
                           parent=mid + "@" + old[-1]["version"] if old else "",
                           note="版本按同一路径登记顺序生成，仅保存指纹和元数据。"))
        return {"key": key}
    row = db.execute("SELECT value FROM items WHERE key=?", (key,)).fetchone()
    if not row or key.startswith("note:"):
        raise ValueError("找不到记录")
    entry = json.loads(row[0])
    if action == "note":
        prior = view(db)["notes"].get(key, {})
        if obj["before"] != prior:
            raise ValueError("记录已变化，请刷新")
        put(db, "note:" + key, {k: obj.get(k, "").strip() for k in
                                ("purpose", "result", "title", "date", "tags", "extra")})
        return {}
    if action == "register" and "id" in entry:
        kind = obj["kind"]
        if kind not in {"SIM","ANA","EXP"} or not obj["purpose"].strip():
            raise ValueError("请检查类型与研究目的")
        datetime.date.fromisoformat(obj["date"])
        path = path_of(obj["path"])
        num = kind + "-" + uuid.uuid4().hex[:12]
        fields = {k: obj[k].strip() for k in ("date", "purpose", "result", "extra", "title")}
        put(db, num, dict(run=num, model=key, kind=kind, status="补录", path=str(path),
                          sha256=digest(path), parameters=json.dumps(fields, ensure_ascii=False)))
        return {"run": num}
    if action == "relink" and "id" in entry:
        path = path_of(obj["path"])
        if path.suffix.lower() != Path(entry["path"]).suffix.lower() or fingerprint(path)[1] != entry["package"]:
            raise ValueError("指纹不同，请单独添加版本")
        entry["alternate"] = str(path)
        put(db, key, entry)
        return {}
    path = path_of(entry.get("alternate") or entry["path"])
    if action == "verify" and "id" in entry:
        if fingerprint(path)[1] != entry["package"]:
            raise ValueError("内容有变化，请重新添加以登记新版本")
        return {"message": "校验一致"}
    if action == "reveal":
        return reveal(path)
    raise ValueError("不支持的操作")


def reveal(path):
        if os.name == "nt":
            subprocess.Popen(["explorer.exe", "/select,", str(path)])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path.parent)])
        return {}


def connect():
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(database)
    db.execute("CREATE TABLE IF NOT EXISTS items(key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    return db


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, obj, status=200):
        html = isinstance(obj, bytes)
        body = obj if html else json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", ("text/html" if html else "application/json") + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        server = self.server
        if self.headers.get("Host") != server.host or not self.path.startswith(server.prefix):
            return self.reply({}, 404)
        route = self.path[len(server.prefix):]
        server.touch = time.monotonic()
        try:
            if self.command == "GET":
                if not route:
                    return self.reply(Path(__file__).with_name("index.html").read_bytes())
                if route == "ping":
                    return self.reply({})
                if route == "data":
                    with closing(connect()) as db:
                        return self.reply(view(db))
            elif self.headers.get("Origin") == "http://" + server.host and self.headers.get_content_type() == "application/json":
                size = int(self.headers.get("Content-Length", "0"))
                if 0 < size <= 100000:
                    obj = json.loads(self.rfile.read(size))
                    with closing(connect()) as db, db:
                        db.execute("BEGIN IMMEDIATE")
                        result = change(db, route, obj)
                    return self.reply(result)
            self.reply({}, 403)
        except Exception as error:
            self.reply({"error": str(error)}, 400)

    do_POST = do_GET


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.host = "127.0.0.1:" + str(server.server_port)
        server.prefix = "/" + secrets.token_urlsafe(24) + "/"
        server.timeout = 3
        server.touch = time.monotonic()
        url = "http://" + server.host + server.prefix
        if "--test" in sys.argv:
            print(url, flush=True)
        else:
            webbrowser.open(url)
        while time.monotonic() - server.touch < 900:
            server.handle_request()
