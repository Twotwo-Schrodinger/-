// 调参宝网页端：调用本地 Python 桥接服务的客户端。
export class LocalPython {
  constructor({ url = "http://127.0.0.1:8765", token = "" } = {}) {
    this.url = url.replace(/\/$/, "");
    this.token = token;
  }

  async #request(path, options = {}) {
    const res = await fetch(this.url + path, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${this.token}`,
        ...(options.headers || {}),
      },
    });
    const data = await res.json();
    if (!data.ok) {
      const err = new Error(data.error || `HTTP ${res.status}`);
      err.traceback = data.traceback;
      throw err;
    }
    return data;
  }

  health() {
    return fetch(this.url + "/health").then((r) => r.json());
  }

  async tasks() {
    return (await this.#request("/tasks")).tasks;
  }

  async run(name, params = {}) {
    return (await this.#request(`/run/${encodeURIComponent(name)}`, {
      method: "POST",
      body: JSON.stringify(params),
    })).result;
  }
}
