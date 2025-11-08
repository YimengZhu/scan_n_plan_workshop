from setuptools import setup, find_packages
import os
from glob import glob

package_name = 'snp_application_web'

setup(
    name=package_name,
    version='7.0.0',
    packages=find_packages(exclude=['backend', 'frontend', 'tests']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'config'), glob('config/*.xml')),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
    ],
    install_requires=[
        'setuptools',
        'fastapi>=0.104.0',
        'uvicorn[standard]>=0.24.0',
        'websockets>=12.0',
        'pydantic>=2.0.0',
        'rclpy',
        'ament-index-python',
    ],
    zip_safe=True,
    maintainer='Reid Christopher',
    maintainer_email='reid.christopher@swri.org',
    description='Web-based SNP application with FastAPI and React',
    license='Apache 2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'snp_web_server = snp_application_web.backend.server:main',
        ],
    },
)

