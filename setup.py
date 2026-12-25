

"""
Setup configuration for cyberseal6x Python SDK.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding="utf-8")

setup(
    name="cyberseal6x",
    version="1.1.0",
    author="CyberSeal6x",
    author_email="security@cyberseal6x.com",
    description="Official typed Python SDK for the CyberSeal6x prompt-security API",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://cyberseal6x.com",
    project_urls={
        "Documentation": "https://cyberseal6x.com/tools/sdk-docs",
        "API Reference": "https://cyberseal6x.com/tools/api-docs",
    },
    packages=find_packages(exclude=["tests", "tests.*", "examples"]),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Security",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
        "Typing :: Typed",
    ],
    python_requires=">=3.8",
    keywords=[
        "cybersecurity",
        "prompt-injection",
        "ai-security",
        "llm-security",
        "prompt-security",
        "security-scanner",
        "threat-detection",
    ],
    license="MIT",
    include_package_data=True,
    zip_safe=False,
)


