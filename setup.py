from setuptools import setup, find_packages

setup(
    name="ap2-demo",
    version="0.1.0",
    description="AP2 技术栈演示项目 - 基于 x402 协议",
    author="Your Name",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    install_requires=[
        "flask>=3.0.0",
        "flask-cors>=4.0.0",
        "requests>=2.31.0",
        "python-dotenv>=1.0.0",
        "pydantic>=2.5.0",
        "loguru>=0.7.2",
    ],
    python_requires=">=3.9",
)

