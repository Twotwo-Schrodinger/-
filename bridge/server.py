"""调参宝本地 Python 桥接服务（只用标准库）。

在你自己的电脑上运行：

    python bridge/server.py --tasks my_tasks.py

网页版调参宝通过 http://127.0.0.1:8765 调用 my_tasks.py 里注册的函数，
传入参数、取回结果。服务只监听本机地址，并要求启动时打印的令牌。
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import secrets
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TASKS: dict = {}


def task(func):
    """装饰器：把一个函数注册为调参宝可调用的任务。

    函数接收关键字参数（网页传来的参数），返回可 JSON 序列化的结果。
    """
    TASKS[func.__name__] = func
    return func


def load_tasks(path: Path) -> None:
    sys.modules.setdefault("bridge_server", sys.modules[__name__])
    spec = importlib.util.spec_from_file_location("user_tasks", path)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(module)


def describe(func) -> dict:
    import inspect

    params = {}
    for name, p in inspect.signature(func).parameters.items():
        default = None if p.default is inspect.Parameter.empty else p.default
        params[name] = {"default": default}
    return {"name": func.__name__, "doc": (func.__doc__ or "").strip(), "params": params}


class Handler(BaseHTTPRequestHandler):
    token: str = ""
    allowed_origins: set[str] = set()

    def _cors(self):
        origin = self.headers.get("Origin", "")
        if "*" in self.allowed_origins or origin in self.allowed_origins:
            self.send_header("Access-Control-Allow-Origin", origin or "*")
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def _send(self, status: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False, default=str).encode()
        self.send_response(status)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self) -> bool:
        return self.headers.get("Authorization", "") == f"Bearer {self.token}"

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        if self.path == "/health":
            return self._send(200, {"ok": True, "python": sys.version.split()[0]})
        if not self._authorized():
            return self._send(401, {"ok": False, "error": "令牌错误"})
        if self.path == "/tasks":
            return self._send(200, {"ok": True, "tasks": [describe(f) for f in TASKS.values()]})
        self._send(404, {"ok": False, "error": "未知路径"})

    def do_POST(self):
        if not self._authorized():
            return self._send(401, {"ok": False, "error": "令牌错误"})
        if not self.path.startswith("/run/"):
            return self._send(404, {"ok": False, "error": "未知路径"})
        name = self.path[len("/run/"):]
        func = TASKS.get(name)
        if func is None:
            return self._send(404, {"ok": False, "error": f"没有名为 {name} 的任务"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            params = json.loads(self.rfile.read(length) or b"{}")
            result = func(**params)
            self._send(200, {"ok": True, "result": result})
        except Exception as exc:  # 把 Python 报错原样带回网页
            self._send(500, {"ok": False, "error": repr(exc), "traceback": traceback.format_exc()})

    def log_message(self, fmt, *args):
        sys.stderr.write("[bridge] " + fmt % args + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="调参宝本地 Python 桥接服务")
    ap.add_argument("--tasks", required=True, type=Path, help="定义 @task 函数的 Python 文件")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--token", default=None, help="不填则随机生成")
    ap.add_argument("--allow-origin", action="append", default=None,
                    help="允许访问的网页来源，可多次指定；默认允许任何来源（仍需令牌）")
    args = ap.parse_args(argv)

    load_tasks(args.tasks.resolve())
    Handler.token = args.token or secrets.token_urlsafe(16)
    Handler.allowed_origins = set(args.allow_origin or ["*"])

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"调参宝桥接已启动: http://127.0.0.1:{args.port}")
    print(f"令牌: {Handler.token}")
    print(f"已注册任务: {', '.join(TASKS) or '（无）'}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
