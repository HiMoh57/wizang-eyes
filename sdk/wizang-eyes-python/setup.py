from setuptools import setup, find_packages

setup(
    name="wizang-eyes",
    version="0.1.0",
    packages=find_packages(),
    install_requires=["httpx>=0.25.0"],
    python_requires=">=3.9",
    author="Wizang",
    description="Python SDK for Wizang EYES — AI agent perception & grounding infrastructure",
)
