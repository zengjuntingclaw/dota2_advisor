"""
安装 Dota2 智能出装助手所需依赖
用法: pip install -r requirements.txt
"""
import subprocess
import sys
import os

REQUIREMENTS = [
    "flask>=3.0.0",
    "flask-cors>=4.0.0",
    "requests>=2.31.0",
    "PyQt5>=5.15.0",
]

def install():
    print("=" * 50)
    print("Dota2 智能出装助手 - 依赖安装")
    print("=" * 50)
    print()
    for pkg in REQUIREMENTS:
        print(f"正在安装: {pkg} ...", end=" ", flush=True)
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", pkg, "-q"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            print("✅")
        except subprocess.CalledProcessError:
            print("❌ 失败，请手动运行: pip install " + pkg)
    print()
    print("✅ 依赖安装完成！")
    print()
    print("接下来运行:")
    print("  python run.py")


if __name__ == "__main__":
    # 先升级 pip
    print("正在升级 pip...")
    subprocess.call([sys.executable, "-m", "pip", "install", "--upgrade", "pip", "-q"])
    install()
