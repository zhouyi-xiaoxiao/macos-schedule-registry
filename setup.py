from setuptools import find_packages, setup
setup(name="macos-schedule-registry", version="0.1.0", package_dir={"": "src"}, packages=find_packages("src"), entry_points={"console_scripts": ["sched-registry=macos_schedule_registry.cli:main"]})
