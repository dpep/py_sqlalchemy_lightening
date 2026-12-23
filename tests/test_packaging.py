#!/usr/bin/env python

import importlib
import subprocess
import sys
import unittest

import sql_lightning.sqlalchemy
from sql_lightning.sqlalchemy import association


class PackagingTest(unittest.TestCase):
    def assertNotLoaded(self, module, unwanted, setup=''):
        code = f'{setup}\nimport sys, {module}; sys.exit({unwanted!r} in sys.modules)'
        subprocess.run([ sys.executable, '-c', code ], check=True)


    def test_backends_are_independent(self):
        self.assertNotLoaded('sql_lightning', 'sqlalchemy')
        self.assertNotLoaded('sql_lightning', 'django')
        self.assertNotLoaded('sql_lightning.sqlalchemy', 'django')
        self.assertNotLoaded(
            'sql_lightning.django',
            'sqlalchemy',
            setup='from django.conf import settings; settings.configure(); '
                'import django; django.setup()',
        )


    def test_former_name(self):
        with self.assertWarns(DeprecationWarning):
            former = importlib.import_module('sqlalchemy_lightening')

        self.assertIs(
            sql_lightning.sqlalchemy.LightningBase,
            former.LighteningBase
        )
        self.assertIs(
            sql_lightning.sqlalchemy.relationship,
            former.relationship
        )

        # shares state set by init_assocs()
        self.assertIs(
            association,
            importlib.import_module('sqlalchemy_lightening.association')
        )



if __name__ == '__main__':
    unittest.main()
