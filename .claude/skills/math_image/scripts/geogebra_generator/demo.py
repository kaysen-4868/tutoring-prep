# -*- coding: utf-8 -*-
"""
演示脚本 - 演示 geogebra_api.py 的多种用法

基础用法:
    python demo.py

高级用法（使用 AI 解析自然语言）:
    python demo.py --api-key your_api_key

批量生成:
    python demo.py --batch
"""

import os
import sys

# 确保能找到 geogebra_api.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from geogebra_api import (
    generate_math_image, ggb,
    generate_3d_math_image, ggb3d, MathPlotter3D, GGB3DExporter
)


def demo_basic():
    """基础用法演示 - 使用规则解析（不需要 API key）"""
    output_dir = os.path.dirname(os.path.abspath(__file__))

    print("=" * 60)
    print("GeoGebra API 基础演示（规则解析）")
    print("=" * 60)

    cases = [
        ("y=x^2 抛物线", "画出y=x^2在[-5,5]上的图像", "demo_parabola.png"),
        ("y=sin(x) 正弦", "绘制y=sin(x)在[-8,8]上的图像", "demo_sin.png"),
        ("y=1/x 反比例", "画出y=1/x在[-5,5]上的图像", "demo_reciprocal.png"),
        ("y=sqrt(x) 平方根", "画出y=sqrt(x)在[0,9]上的图像", "demo_sqrt.png"),
        ("y=x^3 三次函数", "画出y=x^3在[-3,3]上的图像", "demo_cubic.png"),
    ]

    results = []
    for title, text, filename in cases:
        output_path = os.path.join(output_dir, filename)
        print(f"\n[{title}]")
        print(f"  输入: {text}")

        result = generate_math_image(
            text=text,
            output_path=output_path,
            title=title
        )

        status = "[PASS]" if result["success"] else "[FAIL]"
        print(f"  结果: {status} {result['output_path']}")
        print(f"  方式: {result['method']}")
        if result.get("commands"):
            for c in result["commands"]:
                print(f"  命令: [{c['type']}] {c.get('expr', c.get('label', ''))}")
        if result.get("error"):
            print(f"  错误: {result['error']}")
        results.append(result)

    return results


def demo_geometry():
    """几何图形绘制演示"""
    output_dir = os.path.dirname(os.path.abspath(__file__))

    print("\n" + "=" * 60)
    print("几何图形演示")
    print("=" * 60)

    geometry_cases = [
        ("直角三角形", "画直角三角形，点A(0,0)，点B(4,0)，点C(0,3)", "demo_rt_triangle.png"),
        ("圆形", "圆心在(0,0)，半径为3", "demo_circle.png"),
        ("点", "绘制点A(2,3)和点B(-1,1)和点C(0,-2)", "demo_points.png"),
    ]

    for title, text, filename in geometry_cases:
        output_path = os.path.join(output_dir, filename)
        print(f"\n[{title}]")
        print(f"  输入: {text}")

        result = generate_math_image(
            text=text,
            output_path=output_path,
            title=title
        )

        status = "[PASS]" if result["success"] else "[FAIL]"
        print(f"  结果: {status} {result['output_path']}")
        if result.get("commands"):
            for c in result["commands"]:
                if c["type"] == "point":
                    print(f"  命令: [point] {c['label']}({c['x']},{c['y']})")
                else:
                    print(f"  命令: [{c['type']}] {c.get('label', '')}")


def demo_ai_parsing(api_key):
    """使用 AI 解析自然语言（需要 API key）"""
    output_dir = os.path.dirname(os.path.abspath(__file__))

    print("\n" + "=" * 60)
    print("AI 解析演示（需 Gitee.AI API key）")
    print("=" * 60)

    ai_cases = [
        ("双函数",
         "画出 y=sin(x) 和 y=cos(x) 在 [-6,6] 上的图像",
         "demo_ai_trig.png"),
        ("绘图并标注",
         "画出抛物线 y=x^2-2x-3，标注顶点坐标和与x轴的交点",
         "demo_ai_parabola.png"),
        ("复杂几何",
         "画一个边长为4的正方形，顶点为A(0,0), B(4,0), C(4,4), D(0,4)，并画出对角线",
         "demo_ai_square.png"),
    ]

    for title, text, filename in ai_cases:
        output_path = os.path.join(output_dir, filename)
        print(f"\n[{title}]")
        print(f"  输入: {text}")

        result = generate_math_image(
            text=text,
            output_path=output_path,
            api_key=api_key,
            title=title
        )

        status = "[PASS]" if result["success"] else "[FAIL]"
        print(f"  结果: {status} {result['output_path']}")
        print(f"  方式: {result['method']}")
        if result.get("commands"):
            for c in result["commands"]:
                if c["type"] == "function":
                    print(f"  命令: [function] {c.get('expr', '')}")
                elif c["type"] == "point":
                    print(f"  命令: [point] {c['label']}({c['x']},{c['y']})")
                else:
                    print(f"  命令: [{c['type']}]")
        if result.get("error"):
            print(f"  错误: {result['error']}")


def demo_quick_usage():
    """演示最简调用方式"""
    output_dir = os.path.dirname(os.path.abspath(__file__))

    print("\n" + "=" * 60)
    print("最简调用方式")
    print("=" * 60)

    # 方式1: 使用完整函数名
    output_path = os.path.join(output_dir, "quick_1.png")
    result = generate_math_image("画出y=x^2+1", output_path)
    print(f"  方式1: generate_math_image() -> {result['output_path']}")

    # 方式2: 使用别名 ggb()
    output_path = os.path.join(output_dir, "quick_2.png")
    result = ggb("画出y=-x^2+4", output_path)
    print(f"  方式2: ggb() -> {result['output_path']}")


def demo_batch_generate():
    """批量生成多个数学图片"""
    output_dir = os.path.dirname(os.path.abspath(__file__))

    print("\n" + "=" * 60)
    print("批量生成演示")
    print("=" * 60)

    batch = [
        ("一次函数", "画出y=2x+1在[-5,5]上的图像", "batch_linear.png"),
        ("二次函数", "画出y=(x-1)^2+2在[-3,5]上的图像", "batch_quadratic.png"),
        ("指数函数", "画出y=2^x在[-3,5]上的图像", "batch_exp.png"),
        ("对数函数", "画出y=log(x)在[0.1,5]上的图像", "batch_log.png"),
        ("绝对值函数", "画出y=|x|在[-5,5]上的图像", "batch_abs.png"),
        ("双曲线", "画出y=1/(x+1)+1在[-5,5]上的图像", "batch_hyperbola.png"),
    ]

    for title, text, filename in batch:
        output_path = os.path.join(output_dir, filename)
        print(f"  生成: {title} ...", end=" ", flush=True)

        result = generate_math_image(
            text=text,
            output_path=output_path,
            title=title,
            width=800,  # 批量生成使用更小的尺寸
            height=600,
        )

        status = "[PASS]" if result["success"] else "[FAIL]"
        print(f"{status}")
        if not result["success"]:
            print(f"    错误: {result.get('error', '')}")


def demo_3d():
    """3D 曲面绘图演示"""
    output_dir = os.path.dirname(os.path.abspath(__file__))

    print("\n" + "=" * 60)
    print("3D 曲面绘图演示")
    print("=" * 60)

    cases = [
        ("抛物面", "z = x**2 + y**2  x[-3,3] y[-3,3]",
         "demo_3d_paraboloid.png", "z = x^2 + y^2 抛物面", 25, -60),
        ("马鞍面", "z = x**2 - y**2  x[-3,3] y[-3,3]",
         "demo_3d_saddle.png", "z = x^2 - y^2 马鞍面", 30, -45),
        ("波纹曲面", "z = sin(sqrt(x**2 + y**2))  x[-8,8] y[-8,8]",
         "demo_3d_sinc.png", "z = sin(√(x²+y²))", 30, -50),
        ("平面", "z = 2*x + 3*y  x[-5,5] y[-5,5]",
         "demo_3d_plane.png", "z = 2x+3y 平面", 25, -60),
        ("余弦正弦积", "z = cos(x) * sin(y)  x[-5,5] y[-5,5]",
         "demo_3d_cossin.png", "z = cos(x)sin(y)", 25, -55),
        ("阻尼波", "z = exp(-(x**2+y**2)/10) * cos(x)  x[-6,6] y[-6,6]",
         "demo_3d_wave.png", "阻尼波面", 30, -50),
        ("正方体", "画一个边长为3的立方体",
         "demo_3d_cube.png", "正方体 (边长=3)", 20, -40),
    ]

    for title, text, filename, plot_title, elev, azim in cases:
        output_path = os.path.join(output_dir, filename)
        print(f"\n[{title}]")
        print(f"  输入: {text}")

        result = generate_3d_math_image(
            text=text,
            output_path=output_path,
            title=plot_title,
            elev=elev,
            azim=azim,
            resolution=30,
        )

        status = "[PASS]" if result["success"] else "[FAIL]"
        print(f"  结果: {status} {result['output_path']}")
        print(f"  表达式: {result['expr']}")





def demo_3d_exporter():
    """GGB3DExporter 模式演示（GeoGebra 风格）"""
    output_dir = os.path.dirname(os.path.abspath(__file__))

    print()
    print('=' * 60)
    print('GGB3DExporter 模式演示（GeoGebra 风格）')
    print('=' * 60)

    # 1. Cube + Cylinder script
    print('[1] ggbCode 脚本: Cube + Cylinder')
    e = GGB3DExporter(width=800, height=600, elev=20, azim=-40)
    e.code("""
        Cube(-2, 0, -1.5, 1.5, -1.5, 1.5)
        Cylinder(1, 2.5, 1.5, 0, 0)
        ShowAxes(true)
    """)
    e.title = 'GGB3DExporter 脚本模式'
    path = e.save(os.path.join(output_dir, 'demo_exporter_script.png'))
    print(f'  保存: {path}')

    # 2. Sphere
    print('[2] 球体: Sphere')
    GGB3DExporter(width=600, height=500, elev=25, azim=-30, show_axes=False,
                  title='Sphere (R=2)').add_sphere(0, 0, 0, 2).save(
                      os.path.join(output_dir, 'demo_exporter_sphere.png'))
    print('  保存 OK')

    # 3. Cone
    print('[3] 圆锥: Cone')
    e2 = GGB3DExporter(width=700, height=550, elev=15, azim=-45,
                       show_axes=True, title='Cone 圆锥')
    e2.add_cone(1.5, 3, 0, -0.5, 0)
    p = e2.save(os.path.join(output_dir, 'demo_exporter_cone.png'))
    print(f'  保存: {p}')

    # 4. Cylinder
    print('[4] 圆柱: Cylinder')
    GGB3DExporter(width=700, height=550, elev=15, azim=-40,
                  show_axes=False, title='Cylinder 圆柱')         .add_cylinder(1.5, 3, 0, 0, 0)         .save(os.path.join(output_dir, 'demo_exporter_cylinder.png'))
    print('  保存 OK')

    # 5. to_base64
    print('[5] Base64 导出（供 Word/PPT 嵌入）')
    e3 = GGB3DExporter(width=400, height=300, show_axes=False, title='Cube')
    e3.add_cube(-1, 1, -1, 1, -1, 1)
    b64 = e3.to_base64()
    print(f'  {b64[:80]}...')
    print(f'  长度: {len(b64)} chars')

    # 6. ggb3d alias
    print('[6] ggb3d() 快捷别名')
    r = ggb3d('画一个正方体', os.path.join(output_dir, 'demo_ggb3d_alias.png'))
    ok = r.get('success', False)
    print(f'  结果: {"OK" if ok else "FAIL"}')

    # 7. Wireframe cube
    print('[7] 线框正方体 (透明无填充)')
    GGB3DExporter(width=700, height=550, elev=20, azim=-40,
                  show_axes=False, title="Wireframe Cube 线框正方体") \
        .add_wireframe_cube(-1.5, 1.5, -1.5, 1.5, -1.5, 1.5,
                            color=(60, 60, 60), width=2) \
        .save(os.path.join(output_dir, 'demo_exporter_wireframe.png'))
    r2 = ggb3d('画一个透明线框正方体', os.path.join(output_dir, 'demo_wireframe_nl.png'),
               elev=20, azim=-40, title="透明线框正方体")
    print(f'  结果: {"OK" if r2.get("success") else "FAIL"}  NL解析: 透明线框正方体')



if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="GeoGebra API 演示脚本")
    parser.add_argument("--api-key", help="Gitee.AI API密钥（开启AI解析）")
    parser.add_argument("--batch", action="store_true", help="批量生成模式")
    args = parser.parse_args()

    print("=" * 60)
    print("  GeoGebra API - 数学图片生成演示")
    print("=" * 60)

    # 基础演示
    demo_basic()
    demo_geometry()
    demo_quick_usage()

    # AI 解析演示（如果有 API key）
    if args.api_key:
        demo_ai_parsing(args.api_key)
    else:
        print("\n" + "=" * 60)
        print("提示: 使用 --api-key YOUR_KEY 可体验AI自然语言解析")
        print("AI解析支持更复杂的自然语言描述，如:")
        print("  '画出y=sin(x)和y=cos(x)在[-6,6]上的图像'")
        print("  '画一个正方形，顶点A(0,0), B(4,0), C(4,4), D(0,4)'")
        print("=" * 60)

    # 3D 演示
    demo_3d()
    demo_3d_exporter()

    # 批量生成
    if args.batch:
        demo_batch_generate()

    output_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"\n所有图片已保存到: {output_dir}\\")
    print("完成!")
