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
# SPDX-FileCopyrightText: 2026 Tsubasa Tashiro
# SPDX-License-Identifier: BSD-3-Clause

import hashlib
from pathlib import Path

import rclpy
from rclpy.node import Node
from std_srvs.srv import Trigger


class DuplicateFinderNode(Node):

    def __init__(self):
        super().__init__('duplicate_finder')

        self.declare_parameter('target_directory', str(Path.home()))

        self.service = self.create_service(
            Trigger,
            'scan_duplicates',
            self.scan_duplicates
        )

        self.get_logger().info('Duplicate Finder is ready.')
        self.get_logger().info(
            f'Target directory: '
            f"{self.get_parameter('target_directory').value}"
        )

    def calculate_hash(self, file_path):
        sha256 = hashlib.sha256()

        with file_path.open('rb') as file:
            for chunk in iter(lambda: file.read(4096), b''):
                sha256.update(chunk)

        return sha256.hexdigest()

    def scan_duplicates(self, request, response):
        target = Path(
            self.get_parameter('target_directory').value
        )

        if not target.exists() or not target.is_dir():
            response.success = False
            response.message = f'Invalid directory: {target}'
            return response

        files_by_size = {}
        errors = []

        for path in target.rglob('*'):
            try:
                if path.is_file() and not path.is_symlink():
                    size = path.stat().st_size
                    files_by_size.setdefault(size, []).append(path)
            except OSError as error:
                errors.append(f'{path}: {error}')

        duplicate_groups = []
        recoverable_size = 0

        for size, paths in files_by_size.items():
            if len(paths) < 2:
                continue

            hash_groups = {}

            for path in paths:
                try:
                    file_hash = self.calculate_hash(path)
                    hash_groups.setdefault(file_hash, []).append(path)
                except OSError as error:
                    errors.append(f'{path}: {error}')

            for same_files in hash_groups.values():
                if len(same_files) > 1:
                    duplicate_groups.append((size, same_files))
                    recoverable_size += size * (len(same_files) - 1)

        lines = [
            f'Scanned directory: {target}',
            f'Duplicate groups: {len(duplicate_groups)}',
            f'Recoverable space: {recoverable_size:,} bytes',
            '',
            'Duplicate files:'
        ]

        if not duplicate_groups:
            lines.append('No duplicate files found.')

        for index, (size, paths) in enumerate(duplicate_groups, 1):
            lines.append(
                f'Group {index} ({size:,} bytes, {len(paths)} copies):'
            )

            for path in paths:
                lines.append(f'  {path}')

        if errors:
            lines.append('')
            lines.append(f'Errors: {len(errors)}')
            lines.extend(errors[:10])

        lines.extend([
            '',
            'No files have been deleted.'
        ])

        response.success = True
        response.message = '\n'.join(lines)

        self.get_logger().info(
            f'Scan completed. Found {len(duplicate_groups)} duplicate groups.'
        )

        return response


def main(args=None):
    rclpy.init(args=args)

    node = DuplicateFinderNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
