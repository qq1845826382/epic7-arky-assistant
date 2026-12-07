"""core.image_io 的 Unicode 安全写图回归（2026-12-02 事故）。

桌面端每日任务在中文仓库目录（``F:\\Project\\亚卡助手``）下源码运行时，
``cv2.imwrite`` 走 ANSI 路径、对非 ASCII 路径静默返回 False ⇒ 每条路线
第一张诊断图就抛「诊断截图保存失败」，整轮任务报废。OpenCV 官方 FAQ 明确
不修 Windows 非 ASCII 路径（issue #4292 / #8512），推荐 ``cv::imencode``
+ 自管文件 IO —— 读侧先例见 ``core.matcher._imdecode_bytes``，
这里钉住对称的写侧封装。
"""

from pathlib import Path

import cv2
import numpy as np
import pytest

from auto_game_unified.core.image_io import write_image


def _roundtrip(path: Path) -> np.ndarray:
    """用 Unicode 安全的字节读取验证落盘内容（不依赖 cv2.imread）。"""
    image = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
    assert image is not None, f"写出的图读不回来: {path}"
    return image


def test_write_image_saves_under_non_ascii_directory(tmp_path: Path):
    image = np.full((6, 8, 3), 127, dtype=np.uint8)
    target = tmp_path / "中文目录" / "样张.png"
    target.parent.mkdir(parents=True)  # 父目录归调用方建，与 cv2.imwrite 语义一致

    write_image(target, image)

    assert target.is_file()
    assert _roundtrip(target).shape == image.shape


def test_write_image_wraps_encode_failure_as_oserror(tmp_path: Path):
    """空图编码必然失败：必须以 OSError 形式上报，不许静默、不许抛 cv2.error。"""
    with pytest.raises(OSError):
        write_image(tmp_path / "broken.png", np.zeros((0, 0, 3), dtype=np.uint8))
