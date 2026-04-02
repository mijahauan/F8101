"""
Setup script for F8101 Radio Control Application
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="f8101-control",
    version="1.0.0",
    author="F8101 Control Project",
    description="GUI application for controlling Icom F8101 HF transceiver via CI-V protocol",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/mijahauan/F8101",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "Topic :: Communications :: Ham Radio",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.11",
    install_requires=[
        "PySide6>=6.10.0",
        "pyserial>=3.5",
    ],
    entry_points={
        "console_scripts": [
            "f8101-gui=f8101_gui_enhanced:main",
            "f8101-cli=f8101_radio:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.ui", "*.csv"],
    },
)
