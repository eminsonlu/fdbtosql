"""
Setup script for fdbtosql
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="fdbtosql",
    version="0.1.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="A tool to migrate Firebird databases to PostgreSQL",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/fdbtosql",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Database",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=[
        "fdb>=2.0.2",
        "psycopg2-binary>=2.9.9",
        "python-dotenv>=1.0.0",
        "click>=8.1.7",
        "tabulate>=0.9.0",
        "tqdm>=4.66.0",
    ],
    entry_points={
        "console_scripts": [
            "fdbtosql=fdbtosql.cli:main",
        ],
    },
)
