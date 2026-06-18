# -*- coding: utf-8 -*-
"""
数学图片生成器
根据自然语言描述生成数学图片（函数图像、几何图形、3D曲��）
"""
import os
import sys
import logging
from datetime import datetime
from typing import Optional, Tuple

# 设置路径
SCRIPT_DIR = os.path.dirname(__file__)
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
GEGEBRA_DIR = os.path.join(SKILL_DIR, '..', 'tutoring_prep', 'scripts', 'geogebra_generator')

# 添加 GeoGebra 路径
sys.path.insert(0, GEGEBRA_DIR)

# 导入 GeoGebra 引擎
GGB_AVAILABLE = False
try:
    from geogebra_api import generate_math_image, generate_3d_math_image, ggb, ggb3d
    from validators import ExpressionValidator, PathValidator
    GGB_AVAILABLE = True
except ImportError as e:
    logging.warning(f"无法导入 geogebra_api: {e}")

# 输出目录（项目根目录下的 教案 文件夹）
# 从 .claude/skills/math_image/scripts 上溯4层到项目根目录
DEFAULT_OUTPUT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..', '..', '..', '教案'))


class MathImageGenerator:
    """数学图片生成器"""

    def __init__(self, output_dir: str = None, api_key: str = None):
        """
        初始化图片生成器

        Args:
            output_dir: 输出目录，默认使用 教案 文件夹
            api_key: Gitee.AI API 密钥（可选，用于 AI 解析模式）
        """
        self.api_key = api_key

        if output_dir is None:
            output_dir = DEFAULT_OUTPUT_DIR

        self.output_dir = os.path.abspath(output_dir)
        os.makedirs(self.output_dir, exist_ok=True)

        self._setup_logger()

    def _setup_logger(self):
        """设置日志记录器"""
        self._logger = logging.getLogger(f"MathImageGenerator[{id(self)}]")
        if not self._logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter(
                '%(asctime)s [%(levelname)s] %(message)s',
                datefmt='%H:%M:%S'
            ))
            self._logger.addHandler(handler)
            self._logger.setLevel(logging.INFO)

    def _sanitize_text(self, text: str, max_len: int = 30) -> str:
        """将文本净化为安全的文件名"""
        if not text:
            return "math_img"

        result = []
        for char in text:
            code = ord(char)
            if (0x4e00 <= code <= 0x9fff or
                0x0041 <= code <= 0x005a or
                0x0061 <= code <= 0x007a or
                0x0030 <= code <= 0x0039 or
                char in '_- '):
                result.append(char)

        filename = ''.join(result).strip()[:max_len]
        return filename or "math_img"

    def _generate_filename(self, description: str, extension: str = ".png") -> str:
        """生成安全的文件名"""
        safe_desc = self._sanitize_text(description, 20)
        timestamp = datetime.now().strftime('%H%M%S')
        filename = f"math_{safe_desc}_{timestamp}{extension}"
        return PathValidator.sanitize_filename(filename)

    def _is_3d_request(self, text: str) -> bool:
        """判断是否为 3D 图片请求"""
        keywords = ['3d', '3D', '曲面', 'z=', '立体', '球', '立方体', '圆柱', '圆锥']
        return any(kw in text.lower() for kw in keywords)

    def generate(self, description: str) -> Tuple[bool, str]:
        """
        根据描述生成数学图片

        Args:
            description: 自然语言描述

        Returns:
            (成功标志, 文件路径或错误信息)
        """
        if not GGB_AVAILABLE:
            return False, "GeoGebra 引擎不可用，请检查 geogebra_api.py 是否存在"

        # 判断是否为 3D 请求
        if self._is_3d_request(description):
            return self._generate_3d(description)
        else:
            return self._generate_2d(description)

    def _generate_2d(self, description: str) -> Tuple[bool, str]:
        """生成 2D 图片（函数图像、几何图形）"""
        filename = self._generate_filename(description)
        output_path = os.path.join(self.output_dir, filename)

        # 验证路径
        safe, msg = PathValidator.validate_output_path(filename, self.output_dir)
        if not safe:
            return False, f"输出路径验证失败: {msg}"

        self._logger.info(f"生成 2D 图片: {description[:50]}...")

        try:
            result = generate_math_image(
                text=description,
                output_path=output_path,
                api_key=self.api_key,
                width=1200,
                height=900,
                title=self._sanitize_text(description, 30),
            )

            if result.get("success"):
                self._logger.info(f"生成成功: {result.get('output_path')}")
                return True, result.get("output_path", output_path)
            else:
                error = result.get("error", "未知错误")
                self._logger.error(f"生成失败: {error}")
                return False, f"生成失败: {error}"

        except Exception as e:
            self._logger.error(f"生成异常: {e}")
            return False, f"生成异常: {str(e)}"

    def _generate_3d(self, description: str) -> Tuple[bool, str]:
        """生成 3D 图片（曲面、立体几何）"""
        filename = self._generate_filename(description)
        output_path = os.path.join(self.output_dir, filename)

        # 验证路径
        safe, msg = PathValidator.validate_output_path(filename, self.output_dir)
        if not safe:
            return False, f"输出路径验证失败: {msg}"

        self._logger.info(f"生成 3D 图片: {description[:50]}...")

        try:
            result = generate_3d_math_image(
                text=description,
                output_path=output_path,
                width=1200,
                height=900,
                title=self._sanitize_text(description, 30),
                elev=25,
                azim=-60,
            )

            if result.get("success"):
                self._logger.info(f"生成成功: {result.get('output_path')}")
                return True, result.get("output_path", output_path)
            else:
                error = result.get("error", "未知错误")
                self._logger.error(f"生成失败: {error}")
                return False, f"生成失败: {error}"

        except Exception as e:
            self._logger.error(f"生成异常: {e}")
            return False, f"生成异常: {str(e)}"


def main():
    """命令行测试"""
    print("=" * 50)
    print("数学图片生成器测试")
    print("=" * 50)

    if not GGB_AVAILABLE:
        print("[FAIL] GeoGebra 引擎不可用")
        return

    generator = MathImageGenerator()

    # 测试 2D 图片
    print("\n--- 测试 2D 函数图像 ---")
    success, result = generator.generate("画 y=x^2 在[-3,3]区间的图像")
    print(f"结果: {'成功' if success else '失败'} - {result}")

    # 测试几何图形
    print("\n--- 测试几何图形 ---")
    success, result = generator.generate("画一个直角三角形，点A(0,0)，点B(4,0)，点C(0,3)")
    print(f"结果: {'成功' if success else '失败'} - {result}")


if __name__ == "__main__":
    main()