"""Setup script for DataFlowForge."""

from setuptools import setup, find_packages

setup(
    name="dataflowforge",
    version="1.0.0",
    description="Lightweight AI data pipeline orchestration engine",
    author="DataFlowForge Team",
    python_requires=">=3.10",
    packages=find_packages(),
    install_requires=[
        "pyyaml>=6.0",
        "rich>=13.0",
    ],
    extras_require={
        "web": ["flask>=3.0"],
        "api": ["requests>=2.31"],
        "all": ["flask>=3.0", "requests>=2.31"],
    },
    entry_points={
        "console_scripts": [
            "dataflowforge=dataflowforge.cli:main",
        ],
    },
    include_package_data=True,
)
