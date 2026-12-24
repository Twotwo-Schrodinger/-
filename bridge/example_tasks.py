"""示例任务文件。把这里换成你自己的计算代码。"""

import math

from bridge_server import task


@task
def evaluate(x: float = 1.0, y: float = 2.0):
    """给一组参数打分（示例：Rosenbrock 函数，越小越好）。"""
    return {"score": (1 - x) ** 2 + 100 * (y - x * x) ** 2}


@task
def sweep(param: str = "x", start: float = 0.0, stop: float = 2.0, steps: int = 11, fixed: float = 1.0):
    """对一个参数做扫描，返回每个取值的得分。"""
    rows = []
    for i in range(steps):
        v = start + (stop - start) * i / max(steps - 1, 1)
        x, y = (v, fixed) if param == "x" else (fixed, v)
        rows.append({param: v, "score": evaluate(x=x, y=y)["score"]})
    return rows


@task
def damped_oscillator(gamma: float = 0.1, omega: float = 1.0, t_max: float = 20.0, n: int = 200):
    """示例物理模型：阻尼振子 x(t)。"""
    ts = [t_max * i / (n - 1) for i in range(n)]
    return {"t": ts, "x": [math.exp(-gamma * t) * math.cos(omega * t) for t in ts]}
