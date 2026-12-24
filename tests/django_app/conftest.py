import django
import pytest
from django.conf import settings
from django.core.management import call_command

settings.configure(
    DATABASES={
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': ':memory:',
        },
    },
    DEFAULT_AUTO_FIELD='django.db.models.AutoField',
    INSTALLED_APPS=[ 'tests.django_app' ],
)
django.setup()


@pytest.fixture(scope='session', autouse=True)
def database():
    call_command('migrate', run_syncdb=True, verbosity=0)
