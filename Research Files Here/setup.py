# setup.py
from setuptools import setup, find_packages

setup(
    name="terazap-eyes",
    version="0.1.0",
    description="Semantic map extraction layer for AI browser agents",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="Terazap",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[
        "playwright>=1.40.0",

        # tiktoken Optional: for accurate token counting in benchmarks
        "tiktoken>=0.5.0"
    ],
    
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Directly",
    ],
)