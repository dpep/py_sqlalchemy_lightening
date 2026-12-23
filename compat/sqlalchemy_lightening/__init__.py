'''Forwards to sql_lightning.sqlalchemy'''

import sys
import warnings

from sql_lightning import __version__, result_list
from sql_lightning.sqlalchemy import LightningBase as LighteningBase
from sql_lightning.sqlalchemy import (
    ResultList,
    association,
    backref,
    query,
    relationship,
)

__all__ = [
    'LighteningBase',
    'relationship',
    'backref',
]


warnings.warn(
    'sqlalchemy_lightening is now sql_lightning: '
    'import from sql_lightning.sqlalchemy instead',
    DeprecationWarning,
    stacklevel=2,
)


# alias submodules, so module state (eg. the Association class) is shared
for _name in ('association', 'query', 'relationship', 'result_list'):
    _package = 'sql_lightning' if _name == 'result_list' else 'sql_lightning.sqlalchemy'
    sys.modules[f'{__name__}.{_name}'] = sys.modules[f'{_package}.{_name}']
