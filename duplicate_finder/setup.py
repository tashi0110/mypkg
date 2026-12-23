# SPDX-FileCopyrightText: 2026 Tsubasa Tashiro
# SPDX-License-Identifier: BSD-3-Clause
from setuptools import find_packages, setup

package_name = 'duplicate_finder'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Tsubasa Tashiro',
    maintainer_email='s25c1062yt@chibatech.ac.jp',
    description='A ROS 2 package for detecting duplicate files',
    license='BSD-3-Clause',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'duplicate_finder = duplicate_finder.duplicate_finder_node:main',
        ],
    },
)
