import os
from setuptools import setup, find_packages
from setuptools.command.egg_info import egg_info as _egg_info

class CustomEggInfo(_egg_info):
    def initialize_options(self):
        os.makedirs('dist', exist_ok=True)
        super().initialize_options()
        self.egg_base = 'dist'

setup(
    name="shnode",
    version="0.1.0",
    description="A brief description of the project.",
    long_description = open("README.md", "r").read() if os.path.exists("README.md") else "",
    long_description_content_type="text/markdown",
    author="Shiftline AI",
    author_email="your.email@example.com",  
    url="https://github.com/shiftlineai/shnode",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    include_package_data=True,
    python_requires=">=3.10",  # Minimum Python version required
    install_requires=[
        # List dependencies here, e.g., 'requests>=2.25.1', 'numpy>=1.21.0'
    ],
    extras_require={
        "dev": [
            "pylint>=3.0.0",
            "pytest>=8.0.0"
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "Operating System :: OS Independent",
    ],
    command_options={
        'egg_info': {
            'egg_base': ('setup.py', 'dist')
        }
    },
    cmdclass={
        'egg_info': CustomEggInfo,
    },
)
