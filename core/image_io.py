"""Unicode 安全的图片文件读写辅助。

为什么需要：Windows 官方构建的 OpenCV 用 ``fopen``（ANSI 路径）做文件 IO，
非 ASCII 路径（如中文安装/仓库目录）下 ``cv2.imwrite`` 静默返回 False、
``cv2.imread`` 返回 None —— OpenCV 官方 FAQ 明确不为
``cv::imread``/``cv::imwrite`` 提供宽字符 API（issue #4292 / #8512），
推荐改用 ``cv::imencode``/``cv::imdecode`` 走内存 buffer、文件 IO 交给
用户代码。这里把「编码/解码」与「文件读写」彻底分开：

- 文件字节 IO 走 ``np.fromfile`` / ``Path.write_bytes``（Python 层，
  Windows 宽字符 API，中文路径安全）；
- 图像编解码仍用 OpenCV（``imencode``/``imdecode``），与
  ``cv2.imread``/``cv2.imwrite`` 同一套编解码器，产出字节一致。

2026-12-02 事故：桌面端每日任务在中文仓库目录下源码运行，
``runtime._write_image`` 的 ``cv2.imwrite`` 对每张诊断图返回 False ⇒
抛「诊断截图保存失败」，第一条路线即报废、整轮任务中止。读侧此前已有
同样问题的两处局部修复（``core.matcher._imdecode_bytes``、
``games.epic7.hero_match._read_image``），本模块是两边共用的收口。
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def read_image(path: str | Path, flags: int = cv2.IMREAD_COLOR) -> np.ndarray | None:
    """读图（BGR），路径含非 ASCII 字符也能用；读不出时返回 ``None``。

    与 ``cv2.imread`` 语义一致（None 表示不存在/空文件/解码失败），
    但不认识的路径**不会**往 stderr 刷 OpenCV WARN。
    """
    try:
        data = np.fromfile(path, dtype=np.uint8)
    except OSError:
        return None
    if data.size == 0:
        return None
    return cv2.imdecode(data, flags)


def write_image(path: str | Path, image: np.ndarray) -> None:
    """把 BGR 图写成 PNG，路径含非 ASCII 字符也能用（``cv2.imwrite`` 不能）。

    与调用方原来的 ``cv2.imwrite`` 语义一致：直接写目标文件（非原子），
    失败抛 ``OSError``（编码失败或写盘失败）——**不**静默返回 False。
    """
    try:
        ok, encoded = cv2.imencode(".png", image)
    except cv2.error as error:
        raise OSError(f"图像编码失败: {path}") from error
    if not ok:
        raise OSError(f"图像编码失败: {path}")
    Path(path).write_bytes(encoded.tobytes())
