# 调参宝

## 连接本地 Python

网页版调参宝通过一个运行在你电脑上的小服务调用本地 Python。只用 Python 标准库，不需要安装任何包。

1. 把要调用的计算写成函数，加上 `@task`（参考 `bridge/example_tasks.py`）：

   ```python
   from bridge_server import task

   @task
   def evaluate(lr: float = 0.01, depth: int = 3):
       """返回这组参数的得分"""
       return {"score": ...}
   ```

2. 启动桥接：

   ```bash
   python bridge/server.py --tasks 你的任务文件.py
   ```

   终端会打印地址（默认 `http://127.0.0.1:8765`）和一个令牌。

3. 打开网页（本地预览可用 `python -m http.server 8000 -d web`，再访问 http://localhost:8000），填入令牌，点“连接”，选任务、填参数、运行。

在自己的网页代码里也可以直接用：

```js
import { LocalPython } from "./bridge.js";
const py = new LocalPython({ token: "终端里的令牌" });
const result = await py.run("evaluate", { lr: 0.1, depth: 5 });
```

### 安全

- 服务只监听 `127.0.0.1`，别的电脑访问不到。
- 每个请求都要带令牌；网页只能调用你用 `@task` 注册的函数，不能执行任意代码。
- 部署到正式网址后，可以用 `--allow-origin https://你的网址` 只允许这个网页访问。
- Python 报错会连同 traceback 返回网页，方便排查。
