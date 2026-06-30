# -*- coding: utf-8 -*-
"""
数学图片安全服务 - MathImageService

提供安全的数学图片生成接口，集成了 geogebra_generator 的能力，
同时通过参数验证确保安全性。

用法:
    service = MathImageService(api_key="your_key")
    img_path = service.generate_for_knowledge_point(kp, student_info, index)
"""
import os
import sys
import logging

# 脚本所在目录（用于计算项目根目录下的绝对路径）
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
from datetime import datetime
from typing import Optional, Dict, Any, Tuple

# 尝试导入 geogebra_api（保持独立，不修改原文件）
GGB_AVAILABLE = False
try:
    sys.path.insert(0, os.path.dirname(__file__))
    from geogebra_api import (
        generate_math_image,
        generate_3d_math_image,
        ggb,
        ggb3d,
    )
    GGB_AVAILABLE = True
except ImportError as e:
    logging.warning(f"无法导入 geogebra_api: {e}")

# 导入验证器
from validators import ExpressionValidator, PathValidator, mask_api_key


class MathImageGenerationError(Exception):
    """数学图片生成错误（可恢复）"""
    pass


class ValidationError(Exception):
    """参数验证错误（用户输入问题）"""
    pass


class MathImageService:
    """
    数学图片安全服务

    提供统一的图片生成接口，集成了2D函数图像和3D曲面图的生成能力。
    所有参数都经过严格验证，确保安全性。
    """

    # 默认配置（项目根目录下的 教案 文件夹）
    # 从 math_image/scripts/geogebra_generator 上溯3层到项目根目录
    DEFAULT_OUTPUT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..', '..', '教案'))
    DEFAULT_WIDTH = 1200
    DEFAULT_HEIGHT = 900
    DEFAULT_DPI = 150
    MAX_RETRIES = 2
    TIMEOUT_SECONDS = 60

    # 允许的图片扩展名
    ALLOWED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp'}

    def __init__(
        self,
        api_key: Optional[str] = None,
        output_dir: str = None,
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
    ):
        """
        初始化数学图片服务

        参数:
            api_key: Gitee.AI API密钥（可选，用于AI解析模式）
            output_dir: 输出目录，默认为项目根目录下的"教案"文件夹
            width: 默认图片宽度
            height: 默认图片高度
        """
        self.api_key = api_key
        self.width = width
        self.height = height

        # 设置输出目录
        if output_dir is None:
            output_dir = self.DEFAULT_OUTPUT_DIR

        # 验证输出目录
        safe, msg = self._validate_output_dir(output_dir)
        if not safe:
            raise ValidationError(f"输出目录无效: {msg}")

        self.output_dir = os.path.abspath(output_dir)

        # 创建输出目录
        os.makedirs(self.output_dir, exist_ok=True)

        # 初始化日志
        self._setup_logger()

        # 检查 geogebra_api 是否可用
        if not GGB_AVAILABLE:
            self._logger.warning("geogebra_api 不可用，图片生成功能受限")

    def _setup_logger(self):
        """设置日志记录器"""
        self._logger = logging.getLogger(f"MathImageService[{id(self)}]")
        if not self._logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter(
                '%(asctime)s [%(levelname)s] %(message)s',
                datefmt='%H:%M:%S'
            ))
            self._logger.addHandler(handler)
            self._logger.setLevel(logging.WARNING)

    def _validate_output_dir(self, output_dir: str) -> Tuple[bool, str]:
        """验证输出目录安全性"""
        if not output_dir or not isinstance(output_dir, str):
            return False, "目录路径无效"

        try:
            # 规范化路径
            abs_path = os.path.abspath(output_dir)
            # 禁止敏感目录（Unix）
            unix_sensitive = ['/etc', '/usr', '/bin', '/sbin', '/sys', '/proc']
            for s in unix_sensitive:
                if abs_path.startswith(s) or abs_path == s:
                    return False, f"禁止使用系统目录: {s}"
            # 禁止敏感目录（Windows）
            abs_path_upper = abs_path.upper()
            windows_sensitive = [
                'C:\\WINDOWS', 'C:\\WINDOWS\\SYSTEM32',
                'C:\\PROGRAM FILES', 'C:\\PROGRAM FILES (X86)',
                'C:\\SYSTEM32', '\\WINDOWS', '\\SYSTEM32',
            ]
            for s in windows_sensitive:
                if abs_path_upper.startswith(s.upper()) or abs_path_upper == s.upper():
                    return False, f"禁止使用系统目录: {s}"
            return True, ""
        except Exception as e:
            return False, str(e)

    def _sanitize_text_for_filename(self, text: str, max_len: int = 50) -> str:
        """将文本净化为安全的文件名"""
        if not text:
            return "unnamed"

        # 移除危险字符，只保留中文、英文、数字
        result = []
        for char in text:
            code = ord(char)
            # 允许中文、英文、数字、常见符号
            if (0x4e00 <= code <= 0x9fff or  # 中文
                0x0041 <= code <= 0x005a or  # 大写英文
                0x0061 <= code <= 0x007a or  # 小写英文
                0x0030 <= code <= 0x0039 or  # 数字
                char in '_- '):              # 常见分隔符
                result.append(char)

        filename = ''.join(result).strip()[:max_len]
        return filename or "unnamed"

    def _generate_filename(
        self,
        student_name: str,
        topic: str,
        suffix: str,
        extension: str = ".png"
    ) -> str:
        """生成安全的文件名"""
        # 净化各部分
        name = self._sanitize_text_for_filename(student_name, 20)
        topic = self._sanitize_text_for_filename(topic, 30)
        suffix = self._sanitize_text_for_filename(suffix, 20)

        # 组合
        filename = f"{name}_{topic}_{suffix}{extension}"
        return PathValidator.sanitize_filename(filename)

    def _call_geogebra(
        self,
        text: str,
        output_path: str,
        width: int,
        height: int,
        title: str,
        use_ai: bool = False,
    ) -> Dict[str, Any]:
        """
        调用 geogebra_api 生成图片

        参数:
            text: 自然语言描述
            output_path: 输出路径
            width: 宽度
            height: 高度
            title: 标题
            use_ai: 是否使用AI解析

        返回:
            结果字典
        """
        if not GGB_AVAILABLE:
            return {
                "success": False,
                "error": "geogebra_api 不可用",
                "output_path": None,
            }

        # 选择生成函数
        gen_func = generate_math_image

        # 调用生成（带错误处理）
        try:
            result = gen_func(
                text=text,
                output_path=output_path,
                api_key=self.api_key if use_ai else None,
                width=width,
                height=height,
                title=title,
            )
            return result
        except Exception as e:
            self._logger.warning(f"图片生成异常: {e}")
            return {
                "success": False,
                "error": str(e),
                "output_path": None,
            }

    def _extract_expression_from_knowledge_point(
        self,
        kp: dict
    ) -> Tuple[Optional[str], str]:
        """
        从知识点字典中提取表达式和描述

        返回:
            (表达式或None, 描述文本)
        """
        # 常见数学关键词
        math_keywords = [
            '函数', '方程', '不等式', '曲线', '图像', '图形',
            'sin', 'cos', 'tan', 'log', 'sqrt', 'exp', '幂', '根'
        ]

        name = kp.get('名称', '')
        definition = kp.get('定义', '')
        explanation = kp.get('解释', '')

        # 组合搜索文本
        search_text = f"{name} {definition} {explanation}"

        # 检测是否包含数学表达式
        # 简单的 y= 或 z= 模式检测
        import re

        # 匹配 y=... 模式
        y_pattern = re.search(r'y\s*=\s*([^，。,.！!？?\n]+)', search_text)
        if y_pattern:
            expr = y_pattern.group(1).strip()
            # 验证表达式
            safe, msg = ExpressionValidator.validate_expr(expr)
            if safe:
                return expr, f"y={expr}"

        # 匹配 z=... 模式（3D）
        z_pattern = re.search(r'z\s*=\s*([^，。,.！!？?\n]+)', search_text)
        if z_pattern:
            expr = z_pattern.group(1).strip()
            safe, msg = ExpressionValidator.validate_expr(expr)
            if safe:
                return expr, f"z={expr}"

        return None, name

    def _extract_expression_from_example(
        self,
        example: dict
    ) -> Tuple[Optional[str], str]:
        """
        从例题字典中提取表达式

        返回:
            (表达式或None, 题目文本)
        """
        import re

        question = example.get('题', '')

        # 检测数学表达式
        # 匹配等式或不等式
        eq_pattern = re.search(
            r'[xyzf]\s*\([^)]*\)\s*[=><]',
            question
        )
        if eq_pattern:
            # 可能是函数表达式
            return None, question

        # 匹配数字表达式
        expr_pattern = re.search(
            r'(?:y|z|f)\s*=\s*([^\s,，。（）( )]+)',
            question
        )
        if expr_pattern:
            expr = expr_pattern.group(1)
            safe, _ = ExpressionValidator.validate_expr(expr)
            if safe:
                return expr, question

        return None, question

    def generate_for_knowledge_point(
        self,
        kp: dict,
        student_info: dict,
        index: int = 1
    ) -> Optional[str]:
        """
        根据知识点生成配图

        优先生成2D函数图像。如果知识点中包含数学表达式，
        则生成对应的函数图像。

        参数:
            kp: 知识点字典，包含 name, 定义, 解释 等字段
            student_info: 学生信息字典
            index: 知识点序号

        返回:
            成功返回图片路径，失败返回 None
        """
        student_name = student_info.get('name', '未知')
        topic = student_info.get('topic', '教案')

        self._logger.info(f"为学生 {student_name} 生成知识点 {index} 配图")

        # 1. 尝试提取表达式
        expr, description = self._extract_expression_from_knowledge_point(kp)

        if expr:
            # 生成文件名
            filename = self._generate_filename(
                student_name, topic, f"知识点{index}", ".png"
            )
            output_path = os.path.join(self.output_dir, filename)

            # 验证输出路径
            safe, msg = PathValidator.validate_output_path(filename, self.output_dir)
            if not safe:
                self._logger.warning(f"输出路径验证失败: {msg}")
                return None

            # 构建生成文本
            gen_text = f"画出 {expr} 的图像"

            # 验证表达式范围
            xmin, xmax = -10.0, 10.0
            safe, msg = ExpressionValidator.validate_expr_range(xmin, xmax)
            if not safe:
                self._logger.warning(f"范围验证失败: {msg}")
                return None

            # 调用生成
            result = self._call_geogebra(
                text=gen_text,
                output_path=output_path,
                width=self.width,
                height=self.height,
                title=description,
                use_ai=bool(self.api_key),
            )

            if result.get("success"):
                self._logger.info(f"知识点配图生成成功: {result.get('output_path')}")
                return result.get("output_path")
            else:
                self._logger.warning(f"知识点配图生成失败: {result.get('error')}")
                return None
        else:
            self._logger.debug(f"知识点 {index} 无可生成的数学表达式")
            return None

    def generate_for_example(
        self,
        example: dict,
        student_info: dict,
        index: int = 1
    ) -> Optional[str]:
        """
        根据例题生成配图

        支持几何题目的图形生成。如果检测到几何描述（如点、线段、圆等），
        则生成对应的几何图形。

        参数:
            example: 例题字典，包含 题、考点、解析 等字段
            student_info: 学生信息字典
            index: 例题序号

        返回:
            成功返回图片路径，失败返回 None
        """
        student_name = student_info.get('name', '未知')
        topic = student_info.get('topic', '教案')

        self._logger.info(f"为学生 {student_name} 生成例题 {index} 配图")

        # 1. 检测是否包含几何描述
        question = example.get('题', '')

        # 几何关键词
        geo_keywords = [
            '点', '线段', '直线', '圆', '三角形', '四边形',
            '平行四边形', '矩形', '正方形', '菱形', '梯形',
            '坐标', '顶点', '圆心', '半径', '边长',
        ]

        has_geometry = any(kw in question for kw in geo_keywords)

        if has_geometry:
            filename = self._generate_filename(
                student_name, topic, f"例题{index}", ".png"
            )
            output_path = os.path.join(self.output_dir, filename)

            # 验证路径
            safe, msg = PathValidator.validate_output_path(filename, self.output_dir)
            if not safe:
                self._logger.warning(f"输出路径验证失败: {msg}")
                return None

            # 直接使用题目作为描述（geogebra_api 会解析）
            result = self._call_geogebra(
                text=f"画{question}",
                output_path=output_path,
                width=self.width,
                height=self.height,
                title=f"例{index}",
                use_ai=bool(self.api_key),
            )

            if result.get("success"):
                self._logger.info(f"例题配图生成成功: {result.get('output_path')}")
                return result.get("output_path")
            else:
                self._logger.warning(f"例题配图生成失败: {result.get('error')}")
                return None
        else:
            self._logger.debug(f"例题 {index} 无可生成的几何图形")
            return None

    def generate_3d_visualization(
        self,
        expr: str,
        title: str = "",
        xmin: float = -5.0,
        xmax: float = 5.0,
        ymin: float = -5.0,
        ymax: float = 5.0,
        elev: float = 25.0,
        azim: float = -60.0,
        resolution: int = 35,
    ) -> Optional[str]:
        """
        生成3D曲面可视化

        参数:
            expr: z = f(x,y) 表达式
            title: 图表标题
            xmin, xmax: X轴范围
            ymin, ymax: Y轴范围
            elev: 仰角（度）
            azim: 方位角（度）
            resolution: 网格分辨率

        返回:
            成功返回图片路径，失败返回 None
        """
        self._logger.info(f"生成3D曲面: {expr}")

        # 1. 验证表达式
        safe, msg = ExpressionValidator.validate_expr(expr)
        if not safe:
            self._logger.warning(f"表达式验证失败: {msg}")
            return None

        # 2. 验证范围
        safe, msg = ExpressionValidator.validate_expr_range(xmin, xmax)
        if not safe:
            self._logger.warning(f"X范围验证失败: {msg}")
            return None

        safe, msg = ExpressionValidator.validate_expr_range(ymin, ymax)
        if not safe:
            self._logger.warning(f"Y范围验证失败: {msg}")
            return None

        # 3. 验证视角
        safe, msg = PathValidator.validate_view_angle(elev, azim)
        if not safe:
            self._logger.warning(f"视角验证失败: {msg}")
            return None

        # 4. 验证分辨率
        safe, msg = PathValidator.validate_resolution(resolution)
        if not safe:
            self._logger.warning(f"分辨率验证失败: {msg}")
            return None

        # 5. 生成文件名
        safe_title = self._sanitize_text_for_filename(title or expr, 30)
        filename = f"3d_{safe_title}.png"
        filename = PathValidator.sanitize_filename(filename)
        output_path = os.path.join(self.output_dir, filename)

        # 6. 验证路径
        safe, msg = PathValidator.validate_output_path(filename, self.output_dir)
        if not safe:
            self._logger.warning(f"输出路径验证失败: {msg}")
            return None

        # 7. 调用生成
        if not GGB_AVAILABLE:
            self._logger.error("geogebra_api 不可用，无法生成3D图像")
            return None

        try:
            result = generate_3d_math_image(
                text=f"z = {expr}  x[{xmin},{xmax}]  y[{ymin},{ymax}]",
                output_path=output_path,
                width=self.width,
                height=self.height,
                elev=elev,
                azim=azim,
                title=title or f"z = {expr}",
                resolution=resolution,
            )

            if result.get("success"):
                self._logger.info(f"3D曲面生成成功: {result.get('output_path')}")
                return result.get("output_path")
            else:
                self._logger.warning(f"3D曲面生成失败: {result.get('error')}")
                return None

        except Exception as e:
            self._logger.error(f"3D曲面生成异常: {e}")
            return None

    def generate_batch(
        self,
        items: list,
        student_info: dict,
        item_type: str = "knowledge_point"
    ) -> Dict[str, Optional[str]]:
        """
        批量生成图片

        参数:
            items: 知识点或例题列表
            student_info: 学生信息字典
            item_type: "knowledge_point" 或 "example"

        返回:
            字典，key 为序号，value 为图片路径或 None
        """
        results = {}

        for i, item in enumerate(items, 1):
            if item_type == "knowledge_point":
                path = self.generate_for_knowledge_point(item, student_info, i)
            elif item_type == "example":
                path = self.generate_for_example(item, student_info, i)
            else:
                path = None

            results[i] = path

        return results

    def generate_from_ai_illustration_spec(self, illustration: dict, output_path: str) -> str:
        """
        根据 AI 生成的 illustration 规格生成配图

        参数:
            illustration: dict, AI 生成的配图规格
                - need_image: bool
                - image_type: str (function_plot | geometry | 3d_surface | chart | none)
                - description: str (自然语言描述)
                - function: str | None (精确函数表达式)
                - x_range: list | None
                - y_range: list | None
                - annotations: list | None
            output_path: str, 输出路径

        返回:
            str: 成功返回图片路径，失败返回 None
        """
        if not illustration or not illustration.get('need_image', False):
            self._logger.debug("不需要配图，跳过")
            return None

        if not GGB_AVAILABLE:
            self._logger.warning("geogebra_api 不可用，无法生成配图")
            return None

        image_type = illustration.get('image_type', '')
        description = illustration.get('description', '')
        function_str = illustration.get('function', '')

        # 文科内容跳过
        if image_type == 'none' or not image_type:
            return None

        try:
            if image_type == 'function_plot' and function_str:
                self._logger.info(f"使用精确函数表达式生成配图: {function_str}")
                result = generate_math_image(
                    text=f"画出 {function_str} 的图像",
                    output_path=output_path,
                    api_key=self.api_key,
                    width=self.width,
                    height=self.height,
                    title=function_str,
                )
                if result.get('success'):
                    return result.get('output_path')

            if description:
                self._logger.info(f"使用自然语言描述生成配图: {description[:50]}...")
                if image_type == '3d_surface':
                    result = generate_3d_math_image(
                        text=description,
                        output_path=output_path,
                        width=self.width,
                        height=self.height,
                        title=description[:30],
                    )
                else:
                    result = generate_math_image(
                        text=description,
                        output_path=output_path,
                        api_key=self.api_key,
                        width=self.width,
                        height=self.height,
                        title=description[:30],
                    )
                if result.get('success'):
                    return result.get('output_path')

            self._logger.warning(f"配图生成失败: 无法处理 illustration 规格")
            return None

        except Exception as e:
            self._logger.warning(f"配图生成异常: {e}")
            return None

    def generate_image_for_plan(self, plan_content: dict, student_info: dict, output_dir: str) -> dict:
        """
        批量遍历教案，为所有需要配图的知识点和例题生成配图

        参数:
            plan_content: dict, 教案内容（AI 生成，含 illustration 字段）
            student_info: dict, 学生信息
            output_dir: str, 输出目录

        返回:
            dict: image_map, {key: 图片路径}
                 key 格式: 'kp_0', 'kp_1', ... 和 'ex_0', 'ex_1', ...
        """
        image_map = {}
        student_name = student_info.get('name', '未知')
        topic = student_info.get('topic', '教案')

        os.makedirs(output_dir, exist_ok=True)

        # 1. 遍历知识点
        knowledge_points = plan_content.get('knowledge_points', [])
        for i, kp in enumerate(knowledge_points):
            illustration = kp.get('illustration', {})
            if illustration.get('need_image', False):
                kp_name = kp.get('名称', f"知识点{i+1}")
                filename = f"{student_name}_{topic}_kp_{i+1}.png"
                output_path = os.path.join(output_dir, filename)

                self._logger.info(f"生成知识点配图 [{i+1}/{len(knowledge_points)}]: {kp_name}")
                img_path = self.generate_from_ai_illustration_spec(illustration, output_path)
                if img_path:
                    image_map[f'kp_{i}'] = img_path
                    self._logger.info(f"  配图生成成功: {img_path}")
                else:
                    self._logger.info(f"  知识点 {kp_name} 跳过配图")
            else:
                self._logger.debug(f"知识点 [{i+1}] 不需要配图")

        # 2. 遍历例题
        examples = plan_content.get('examples', [])
        for i, ex in enumerate(examples):
            illustration = ex.get('illustration', {})
            if illustration.get('need_image', False):
                ex_title = ex.get('题', f"例题{i+1}")[:20]
                filename = f"{student_name}_{topic}_ex_{i+1}.png"
                output_path = os.path.join(output_dir, filename)

                self._logger.info(f"生成例题配图 [{i+1}/{len(examples)}]: {ex_title}")
                img_path = self.generate_from_ai_illustration_spec(illustration, output_path)
                if img_path:
                    image_map[f'ex_{i}'] = img_path
                    self._logger.info(f"  配图生成成功: {img_path}")
                else:
                    self._logger.info(f"  例题 {ex_title} 跳过配图")
            else:
                self._logger.debug(f"例题 [{i+1}] 不需要配图")

        self._logger.info(f"配图生成完成: 共生成 {len(image_map)} 张配图")
        return image_map

    def get_service_info(self) -> dict:
        """获取服务信息"""
        return {
            "available": GGB_AVAILABLE,
            "output_dir": self.output_dir,
            "default_width": self.width,
            "default_height": self.height,
            "api_key_masked": mask_api_key(self.api_key) if self.api_key else None,
        }


# 便捷函数
def create_math_image_service(
    api_key: str = None,
    output_dir: str = None
) -> MathImageService:
    """
    创建数学图片服务的便捷函数

    参数:
        api_key: Gitee.AI API密钥（可选）
        output_dir: 输出目录，默认为项目根目录下的 教案 文件夹

    返回:
        MathImageService 实例
    """
    return MathImageService(api_key=api_key, output_dir=output_dir)


if __name__ == "__main__":
    print("=== MathImageService 测试 ===\n")

    # 创建服务
    try:
        service = MathImageService(output_dir="test_output")
        print(f"✓ 服务创建成功: {service.get_service_info()}")
    except ValidationError as e:
        print(f"✗ 服务创建失败: {e}")
        exit(1)

    # 测试知识点配图生成
    print("\n--- 测试知识点配图生成 ---")

    kp = {
        "名称": "二次函数",
        "定义": "形如 y=ax²+bx+c (a≠0) 的函数",
        "解释": "图像是一条抛物线",
    }

    student_info = {
        "name": "小明",
        "topic": "二次函数",
    }

    path = service.generate_for_knowledge_point(kp, student_info, 1)
    if path:
        print(f"✓ 生成成功: {path}")
    else:
        print("○ 跳过生成（无可用表达式或生成失败）")

    # 测试3D曲面生成
    print("\n--- 测试3D曲面生成 ---")

    path = service.generate_3d_visualization(
        expr="x**2 + y**2",
        title="抛物面",
        xmin=-3, xmax=3,
        ymin=-3, ymax=3,
    )

    if path:
        print(f"✓ 3D生成成功: {path}")
    else:
        print("○ 3D生成失败")

    # 测试危险表达式拦截
    print("\n--- 测试安全验证 ---")

    danger_exprs = [
        "np.sin(x)",      # 禁止的 np
        "__import__('os')",  # 导入攻击
        "x[0]",           # 索引攻击
    ]

    for expr in danger_exprs:
        safe, msg = ExpressionValidator.validate_expr(expr)
        status = "✗ 拦截" if not safe else "○ 放行"
        print(f"  {status}: {expr} ({msg})")

    # 清理测试目录
    import shutil
    if os.path.exists("test_output"):
        shutil.rmtree("test_output")
        print("\n✓ 测试目录已清理")