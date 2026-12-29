# Used by catkin_python_setup() in CMakeLists.txt; do not run directly.
from setuptools import setup
from catkin_pkg.python_setup import generate_distutils_setup

setup(**generate_distutils_setup(packages=["esra_robot"], package_dir={"": "src"}))
