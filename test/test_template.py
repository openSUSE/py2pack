#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright (c) 2017, Sebastian Wagner <sebix@sebix.at>
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
# implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
import os
import os.path
import sys

import pytest

import py2pack


class Args(object):
    run = False
    template = ''
    filename = ''
    name = ''
    version = ''
    source_url = None
    source_glob = None
    local = False
    localfile = ''


compare_dir = os.path.join(os.path.dirname(__file__), 'examples')
maxDiff = None
username = py2pack.get_user_name()


@pytest.mark.parametrize('template, fetch_tarball',
                         [('fedora.spec', True),
                          ('mageia.spec', False),
                          ('opensuse-legacy.spec', False),
                          ('opensuse.dsc', False),
                          ('opensuse.spec', False),
                          ('opensuse.spec', True)])
@pytest.mark.parametrize('project, version',
                         [('py2pack', '0.8.5'),  # legacy setup.py sdist without pyproject.toml
                          ('sampleproject', '3.0.0'),  # PEP517 only sdist without setup.py
                          ('poetry', '1.5.1')])  # poetry build system
def test_template(tmpdir, template, fetch_tarball, project, version):
    """ Test if generated specfile equals to stored one. """

    args = Args()
    args.template = template
    base, ext = template.split(".")
    suffix = '-augmented' if fetch_tarball else ''
    filename = f"{base}{suffix}.{ext}"
    args.filename = filename
    args.name = project
    args.version = version
    reference = os.path.join(compare_dir, f'{args.name}-{filename}')
    if project == 'poetry' and sys.version_info < (3, 11):
        pytest.xfail("Different requirements for python < 3.11")

    if not os.path.exists(reference):
        pytest.xfail("No reference template available")
    with tmpdir.as_cwd():
        if fetch_tarball:
            py2pack.fetch(args)
            py2pack.generate(args)
        else:
            with pytest.warns(UserWarning, match="No tarball"):
                py2pack.generate(args)
        with open(filename) as filehandle:
            written_spec = filehandle.read()
    with open(reference) as filehandle:
        required = filehandle.read()
    required = required.replace('__USER__', username, 1)
    required = required.replace('__YEAR__', str(datetime.date.today().year), 1)
    assert written_spec == required, filehandle


@pytest.mark.parametrize('has_ext_modules, build_requires, expected', [
    (True, ['setuptools'], 1),
    (False, ['setuptools'], 0),
    (True, ['setuptools', 'devel'], 1),
])
def test_opensuse_python_headers(has_ext_modules, build_requires, expected):
    env = py2pack._prepare_template_env(py2pack._get_template_dirs())
    spec = env.get_template('opensuse.spec').render(
        name='example', version='1.0', source_url='example-1.0.tar.gz',
        has_ext_modules=has_ext_modules, build_requires=build_requires)

    assert spec.splitlines().count('BuildRequires:  %{python_module devel}') == expected
