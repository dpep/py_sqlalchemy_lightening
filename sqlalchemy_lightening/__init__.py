__author__ = 'dpepper'
__version__ = '0.7.2'


__all__ = [
  'LighteningBase',
  'relationship',
  'backref',
]


from collections.abc import KeysView, ValuesView

from classproperties import classproperty
from sqlalchemy.orm import declared_attr
from stringcase import snakecase

import sqlalchemy_lightening.query

from .relationship import backref, relationship
from .result_list import ResultList


class LighteningBase(object):
  @declared_attr
  def __tablename__(cls):
    '''generate a default table name, based on class name'''
    return snakecase(cls.__name__)


  @classproperty
  def query_class(cls):
    '''Override, eg. LighteningBase.query_class = db.session.query'''
    pass


  @classproperty
  def query(cls):
    '''query class specific table'''
    if not cls.query_class:
      raise NotImplementedError(
        "%s.query or %s.query_class must be set during setup" % (
          cls.__name__,
          cls.__name__,
        )
      )

    return cls.query_class(cls)


  @classproperty
  def columns(cls):
    '''list columns'''
    return ResultList(cls.__table__.columns)


  @classproperty
  def all(cls):
    '''retrieve all records'''
    return cls.query.all()


  @classproperty
  def first(cls):
    '''retrieve the first record'''
    return cls.query.first()


  @classmethod
  def limit(cls, limit):
    '''retrieve a specified number of records'''
    return cls.query.limit(limit)


  @classproperty
  def count(cls):
    '''retrieve the total number of records'''
    return cls.query.count()


  @classmethod
  def get(cls, id_or_ids):
    """
    Get a record or records based on it's id
      eg.  Person.get(1)
           Person.get([1, 2])

    With a list, records are in the order given and missing ids are skipped.
    """
    assert 1 == len(cls.__table__.primary_key), "compound primary keys not yet supported"
    id_column = list(cls.__table__.primary_key)[0]

    # type cast
    id_type = id_column.type.python_type
    # some types can't be cast to themselves, eg. UUID
    type_cast = lambda id: id if isinstance(id, id_type) else id_type(id)

    if isinstance(id_or_ids, (list, set, KeysView, ValuesView)):
      # eg. get([1, 2, 3])
      ids = list(map(type_cast, id_or_ids))
      res = cls.where(**{ id_column.name : ids }).all()

      # the database may match ids that python considers different,
      # eg. case insensitive strings.  those go last.
      position = { id: i for i, id in enumerate(dict.fromkeys(ids)) }
      res.sort(key=lambda obj: position.get(getattr(obj, id_column.name), len(ids)))
    else:
      # use standard SQLAlchemy
      res = cls.query.session.get(cls, type_cast(id_or_ids))

    return res


  @classmethod
  def where(cls, *args, **kwargs):
    '''
    Query table, eg.
      Person.where(Person.name == 'dpepper')
      Person.where(name='dpepper')
      Person.where(name=['dpepper', 'josh'])
    '''
    return cls.query.where(*args, **kwargs)


  def save(self):
    '''write to the database, within the current transaction'''
    self.query.session.add(self)
    self._flush()
    return self


  def delete(self):
    '''delete from the database, within the current transaction'''
    self.query.session.delete(self)
    self._flush()


  def _flush(self):
    session = self.query.session
    # flushes can't nest, eg. when called from a before_flush hook
    if not session._flushing:
      session.flush()
