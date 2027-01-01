#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright (c) 2015, Sascha Peilicke <sascha@peilicke.de>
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

import os
import unittest
from ddt import ddt, data, unpack

import py2pack
from py2pack import replace_string


@ddt
class Py2packTestCase(unittest.TestCase):
    def setUp(self):
        class Args:
            name = "py2pack"
            version = "0.4.4"
            source_url = None
            source_glob = None
            local = False
            localfile = ""

        self.args = Args()

    @data(
        ('py2pack', 'py2pack-0.6.4.tar.gz',
         'https://files.pythonhosted.org/packages/source/'
         'p/py2pack/py2pack-0.6.4.tar.gz'),
        ("SQLAlchemy", 'SQLAlchemy-1.0.5.tar.gz',
         'https://files.pythonhosted.org/packages/source/'
         'S/SQLAlchemy/SQLAlchemy-1.0.5.tar.gz'),
    )
    @unpack
    def test__get_source_url(self, pypi_name, extension, expected_url):
        self.assertEqual(py2pack._get_source_url(pypi_name, extension),
                         expected_url)

    def test_replace_text(self):
        input_string = 'This is %{name} and %%{name} %{what}. Also, replace %% with %.'
        output_string = replace_string(input_string, {'name': 'replacement', 'what': r'%placeholders%%'})
        expected_output_string = r'This is replacement and %{name} %placeholders%%. Also, replace % with %.'
        self.assertEqual(output_string, expected_output_string)

    def test_list(self):
        py2pack.list_packages(self.args)

    def test_show(self):
        py2pack.show(self.args)

    def test_newest_download_url(self):
        py2pack.fetch_data(self.args)
        url = py2pack.newest_download_url(self.args)
        self.assertTrue("url" in url)
        self.assertTrue("filename" in url)
        filename = "{0}-{1}.tar.gz".format(self.args.name, self.args.version)
        self.assertEqual(url["filename"], filename)
        self.assertEqual(url["packagetype"], "sdist")

    @data(
        (None, [], "FIXME-UNKNOWN"),
        ("Apache-2.0", [], "Apache-2.0"),
        ("", [], "FIXME-UNKNOWN"),
        ("Apache 2.0", [], "Apache-2.0"),
        ("", ["License :: OSI Approved :: Apache Software License"], "Apache-2.0"),
        ("BSD", [], "BSD (FIXME:No SPDX)"),
    )
    @unpack
    def test_normalize_license(self, licenses, classifiers, expected_result):
        d = {'license': licenses, 'classifiers': classifiers}
        py2pack._normalize_license(d)
        self.assertEqual(d['license'], expected_result)

    @data(
        ([""], None),
        (["foobar"], None),
        (["foobar", "License :: OSI Approved :: Apache Software License"],
         "Apache Software License"),
    )
    @unpack
    def test_license_from_classifiers(self, value, expected):
        d = {'classifiers': value}
        self.assertEqual(py2pack._license_from_classifiers(d), expected)

    def test__quote_shell_metacharacters(self):
        self.assertEqual(py2pack._quote_shell_metacharacters("abc"), "abc")
        self.assertEqual(py2pack._quote_shell_metacharacters("abc&"), "'abc&'")

    def test__prepare_template_env(self):
        template_dir = os.path.join(os.path.dirname(
            os.path.abspath(__file__)), '..', 'py2pack', 'templates')
        env = py2pack._prepare_template_env(template_dir)
        self.assertTrue('opensuse.spec' in env.list_templates())
        self.assertTrue('parenthesize_version' in env.filters)
        self.assertTrue('basename' in env.filters)

    @data(
        (
            {'install_requires': ["pywin32>=1.0;sys_platform=='win32'", 'monotonic>=0.1 #comment']},
            {'build_requires': ['setuptools', 'wheel'],
             'install_requires': ['monotonic >= 0.1']},
        ),
        (
            {'install_requires': 'six  >=1.9,!=1.0  # comment\nfoobar>=0.1,>=0.5'},
            {'build_requires': ['setuptools', 'wheel'],
             'install_requires': ['six >= 1.9', 'foobar >= 0.1']}
        ),
        (
            {'setup_requires': 'six  >=1.9,!=1.0  # comment\nfoobar>=0.1,>=0.5'},
            {'build_requires': ['setuptools', 'wheel', 'six >= 1.9', 'foobar >= 0.1']}
        ),
        (
            {'tests_require': ['six  >=1.9', 'foobar>=0.1,>=0.5']},
            {'build_requires': ['setuptools', 'wheel'],
             'tests_require': ['six >= 1.9', 'foobar >= 0.1']}
        ),
        (
            {'tests_require': 'six  >=1.9\nfoobar>=0.1,>=0.5'},
            {'build_requires': ['setuptools', 'wheel'],
             'tests_require': ['six >= 1.9', 'foobar >= 0.1']}
        ),
        (
            {'dependency-groups': {'dev': ['pytest>=9.0.2', 'pytest-asyncio>=1.0.0',
                                           'pytest-httpx>=0.35.0', 'black', 'ruff', 'mypy']}},
            {'build_requires': ['setuptools', 'wheel'],
             'tests_require': ['pytest >= 9.0.2', 'pytest-asyncio >= 1.0.0',
                               'pytest-httpx >= 0.35.0']}
        ),
        (
            {'dependency-groups': {'Dev': ['pytest_cov>=4.1', "pytest-mock; python_version < '3'",
                                           'pytestwatch', {'include-group': 'lint'}],
                                   'lint': ['ruff']}},
            {'build_requires': ['setuptools', 'wheel'],
             'tests_require': ['pytest_cov >= 4.1']}
        ),
        (
            {'dependency-groups': {'dev': ['ruff', 'pytestwatch', 'not a requirement']}},
            {'build_requires': ['setuptools', 'wheel']}
        ),
        (
            {'dependency-groups': {'dev': ['pytest>=9']},
             'project': {'optional-dependencies': {'test': ['pytest>=8', 'hypothesis']}}},
            {'build_requires': ['setuptools', 'wheel'], 'extras_require': {},
             'tests_require': ['pytest >= 8', 'hypothesis']}
        ),
        (
            {'extras_require': {'extra1': ['foobar<=3.0, >= 2.1']}},
            {'build_requires': ['setuptools', 'wheel'],
             'extras_require': {'extra1': ['foobar >= 2.1']}}
        ),
        (
            {'extras_require': {'extra1': 'foobar<=3.0, >= 2.1\ntest1  # comment',
                                'extra2': ['test2']}},
            {'build_requires': ['setuptools', 'wheel'],
             'extras_require': {'extra1': ['foobar >= 2.1', 'test1'],
                                'extra2': ['test2']}}
        ),
        (
            {'build-system': {'requires': ['setuptools']},
             'project': {'dependencies': ['foo', 'bar>=1', 'foobar>2,<3'],
                         'optional-dependencies': {'extra': ['extra1', 'extra2 >2'],
                                                   'test': ['pytest']},
                         'scripts': {'cmd1': 'foo:main', 'cmd2': 'bar:cmd2'},
                         'gui-scripts': {'gui': 'foo:mainview'}}},
            {'build_requires': ['setuptools', 'wheel'],
             'install_requires': ['foo', 'bar >= 1', 'foobar > 2'],
             'extras_require': {'extra': ['extra1', 'extra2 > 2']},
             'tests_require': ['pytest'],
             'console_scripts': ['cmd1', 'cmd2', 'gui']}
        ),
        (
            {'build-system': {'requires': ['flit_core']},
             'tool': {'flit': {
                 'metadata': {
                     'requires': ['foo', 'bar>=1', 'foobar>2,<3'],
                     'requires-extra': {'extra': ['extra1', 'extra2>2'],
                                        'test': ['pytest']}},
                 'scripts': {'cmd': 'foo:main'}}}},
            {'build_requires': ['flit_core'],
             'install_requires': ['foo', 'bar >= 1', 'foobar > 2'],
             'extras_require': {'extra': ['extra1', 'extra2 > 2']},
             'tests_require': ['pytest'],
             'console_scripts': ['cmd']}
        ),
        (
            {'build-system': {'requires': ['hatchling']},
             'project': {'dependencies': ['foo', 'bar>=1', 'foobar>2,<3']}},
            {'build_requires': ['hatchling'],
             'install_requires': ['foo', 'bar >= 1', 'foobar > 2']}
        ),
    )
    @unpack
    def test_canonicalize_setup_data(self, data, updated_data):
        expected_data = data.copy()
        expected_data.update(updated_data)
        expected_data.pop("setup_requires", None)
        py2pack._canonicalize_setup_data(data)
        self.maxDiff = None
        self.assertEqual(data, expected_data)

    @data(
        (
            {'entry_points': "[console_scripts]\nfoo = foo:main"},
            ['foo']
        ),
        (
            {'entry_points': ("[console_scripts]\n"
                              "foo = foo:main\n\n"
                              "bar=abc:xyz\n\n"
                              "[gui_scripts]\n"
                              "baz=baz:main")},
            ['foo', 'bar', 'baz']
        ),
        (
            {'entry_points': {'console_scripts': ['foo = foo:main',
                                                  'bar=bar:main']}},
            ['foo', 'bar']
        )
    )
    @unpack
    def test_canonicalize_setup_data_console_scripts(self, data, expected_data):
        py2pack._canonicalize_setup_data(data)
        self.assertEqual(sorted(list(data['console_scripts'])),
                         sorted(expected_data))
