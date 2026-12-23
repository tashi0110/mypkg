# Copyright 2026 Tsubasa Tashiro
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
#    * Redistributions of source code must retain the above copyright
#      notice, this list of conditions and the following disclaimer.
#
#    * Redistributions in binary form must reproduce the above copyright
#      notice, this list of conditions and the following disclaimer in the
#      documentation and/or other materials provided with the distribution.
#
#    * Neither the name of the Tsubasa Tashiro nor the names of its
#      contributors may be used to endorse or promote products derived from
#      this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
# ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE
# LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
# CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
# SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
# INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
# CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
# ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.


"""Functional tests for the duplicate finder node."""


# SPDX-FileCopyrightText: 2026 Tsubasa Tashiro
# SPDX-License-Identifier: BSD-3-Clause
from duplicate_finder.duplicate_finder_node import DuplicateFinderNode
import pytest
import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.parameter import Parameter
from std_srvs.srv import Trigger


@pytest.fixture(scope='module', autouse=True)
def ros_context():
    """Initialize ROS for this test module."""
    if not rclpy.ok():
        rclpy.init()
    yield
    if rclpy.ok():
        rclpy.shutdown()


@pytest.fixture
def finder_node(tmp_path):
    """Create a node that scans a temporary directory."""
    node = DuplicateFinderNode()
    node.set_parameters([
        Parameter('target_directory', value=str(tmp_path))
    ])
    yield node
    node.destroy_node()


def scan(node):
    """Call the duplicate scanning service callback."""
    return node.scan_duplicates(
        Trigger.Request(),
        Trigger.Response()
    )


def test_detects_duplicate_files(finder_node, tmp_path):
    """Detect identical contents even when filenames differ."""
    content = b'duplicate-content'
    file_a = tmp_path / 'first.txt'
    file_b = tmp_path / 'second.jpg'
    file_a.write_bytes(content)
    file_b.write_bytes(content)

    response = scan(finder_node)

    assert response.success is True
    assert 'Duplicate groups: 1' in response.message
    assert (
        f'Recoverable space: {len(content):,} bytes'
        in response.message
    )
    assert str(file_a) in response.message
    assert str(file_b) in response.message
    assert file_a.exists()
    assert file_b.exists()


def test_does_not_detect_different_contents(
    finder_node, tmp_path
):
    """Do not treat same-sized files with different contents as duplicates."""
    (tmp_path / 'first.txt').write_bytes(b'alpha')
    (tmp_path / 'second.txt').write_bytes(b'bravo')

    response = scan(finder_node)

    assert response.success is True
    assert 'Duplicate groups: 0' in response.message
    assert 'No duplicate files found.' in response.message


def test_rejects_nonexistent_directory(finder_node, tmp_path):
    """Return an error when the target directory does not exist."""
    missing_dir = tmp_path / 'missing'
    finder_node.set_parameters([
        Parameter('target_directory', value=str(missing_dir))
    ])

    response = scan(finder_node)

    assert response.success is False
    assert f'Invalid directory: {missing_dir}' in response.message


def test_scan_duplicates_through_ros_service(
    finder_node, tmp_path
):
    """Detect duplicate files through the ROS 2 service interface."""
    content = b'service-duplicate-content'
    file_a = tmp_path / 'service_first.txt'
    file_b = tmp_path / 'service_second.txt'
    file_a.write_bytes(content)
    file_b.write_bytes(content)

    client_node = rclpy.create_node('duplicate_finder_test_client')
    executor = SingleThreadedExecutor()
    executor.add_node(finder_node)
    executor.add_node(client_node)

    try:
        client = client_node.create_client(Trigger, '/scan_duplicates')
        assert client.wait_for_service(timeout_sec=5.0)

        future = client.call_async(Trigger.Request())
        executor.spin_until_future_complete(future, timeout_sec=5.0)

        assert future.done()
        response = future.result()
        assert response is not None
        assert response.success is True
        assert 'Duplicate groups: 1' in response.message
        assert str(file_a) in response.message
        assert str(file_b) in response.message
        assert file_a.exists()
        assert file_b.exists()
    finally:
        executor.remove_node(finder_node)
        executor.remove_node(client_node)
        executor.shutdown()
        client_node.destroy_node()


def test_detects_duplicates_in_subdirectories(finder_node, tmp_path):
    """Detect identical files inside nested directories."""
    nested_dir = tmp_path / 'subdir' / 'nested'
    nested_dir.mkdir(parents=True)

    content = b'nested-duplicate-content'
    file_a = tmp_path / 'first.txt'
    file_b = nested_dir / 'second.txt'

    file_a.write_bytes(content)
    file_b.write_bytes(content)

    response = scan(finder_node)

    assert response.success is True
    assert 'Duplicate groups: 1' in response.message
    assert str(file_a) in response.message
    assert str(file_b) in response.message


def test_detects_three_duplicate_files(finder_node, tmp_path):
    """Detect three identical files and calculate recoverable space."""
    content = b'three-duplicate-content'
    files = [
        tmp_path / 'first.txt',
        tmp_path / 'second.txt',
        tmp_path / 'third.txt'
    ]

    for file_path in files:
        file_path.write_bytes(content)

    response = scan(finder_node)

    assert response.success is True
    assert 'Duplicate groups: 1' in response.message
    assert '3 copies' in response.message
    assert (
        f'Recoverable space: {len(content) * 2:,} bytes'
        in response.message
    )

    for file_path in files:
        assert str(file_path) in response.message
        assert file_path.exists()
