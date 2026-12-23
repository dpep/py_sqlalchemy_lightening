SQL Lightning
===
Ergonomic queries for SQLAlchemy and Django


#### Install
```bash
pip install sql_lightning[sqlalchemy]
pip install sql_lightning[django]
```


#### Usage
```python
# load by id
Person.get(1)

# load multiple by id
Person.get([1, 2, 3])

# basic filter
Person.where(name='dpepper')

# where `name` in ...
Person.where(name=['dpepper', 'thatguy'])

# mix and match
Person.where(Person.id != 1, name='dpepper')

# standard utilities
Person.all
Person.first
Person.count

# extract values
Person.all.pluck('name')
Person.all.rekey('id', 'name')
```


## SQLAlchemy
```python
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sql_lightning.sqlalchemy import LightningBase


# create base sqlalchemy model
Base = declarative_base()

# extend LightningBase mixin
class Person(LightningBase, Base):
    id = Column(Integer, primary_key=True)
    name = Column(String(250))

engine = create_engine('sqlite:///:memory:')
session = sessionmaker(bind=engine)()

Base.metadata.create_all(engine)

# wire things up
LightningBase.query_class = session.query

# good to go
Person.all

# standard SQLAlchemy query
Person.query
```


## Django
```python
from django.db import models
from sql_lightning.django import LightningBase


class Person(LightningBase):
    name = models.CharField(max_length=250)


# good to go
Person.all

# standard Django manager
Person.objects
```

- `where()` returns a regular `QuerySet` and also accepts `Q` objects
- `Person.name != 'dpepper'` skips rows with a null name, as in SQL. `~Q(name='dpepper')` and `exclude()` include them.
- `save()` and `delete()` write immediately
- build a custom `objects` manager from `LightningQuerySet`, eg. `MyManager.from_queryset(LightningQuerySet)()`
- compare only the queried model's own fields. For related ones, use `where(food__name='taco')`.
- a field that shares a name with a method, eg. `count`, replaces it. Use `Person.objects.count()` instead.


----
[![installs](https://img.shields.io/pypi/dm/sql_lightning.svg?label=installs)](https://pypi.org/project/sql_lightning)
