'''ergonomic queries for Django models'''

from collections.abc import KeysView, ValuesView

from classproperties import classproperty
from django.db import models
from django.db.models.signals import class_prepared
from django.dispatch import receiver

from ..result_list import ResultList
from .columns import add_operators
from .query import LightningQuerySet

__all__ = [
    'LightningBase',
    'LightningQuerySet',
]


class LightningBase(models.Model):
    # a custom replacement should come from LightningQuerySet too,
    # eg. MyManager.from_queryset(LightningQuerySet)()
    objects = LightningQuerySet.as_manager()

    class Meta:
        abstract = True


    @classproperty
    def all(cls):
        '''retrieve all records'''
        return ResultList(cls.objects.all())


    @classproperty
    def first(cls):
        '''retrieve the first record'''
        return cls.objects.first()


    @classproperty
    def count(cls):
        '''retrieve the total number of records'''
        return cls.objects.count()


    @classmethod
    def limit(cls, limit):
        '''retrieve a specified number of records'''
        return cls.objects.limit(limit)


    @classmethod
    def get(cls, id_or_ids):
        '''
        Get a record or records by id, skipping any that don't exist
          eg.  Person.get(1)
               Person.get([1, 2])
        '''
        if id_or_ids is None:
            raise TypeError('id required')

        if isinstance(id_or_ids, (list, set, KeysView, ValuesView)):
            return ResultList(cls.objects.filter(pk__in=list(id_or_ids)))

        return cls.objects.filter(pk=id_or_ids).first()


    @classmethod
    def where(cls, *args, **kwargs):
        '''
        Query table, eg.
          Person.where(Person.name != 'dpepper')
          Person.where(name='dpepper')
          Person.where(name=['dpepper', 'josh'])
        '''
        return cls.objects.where(*args, **kwargs)


    def save(self, *args, **kwargs):
        '''write to the database immediately, as is standard in Django'''
        super().save(*args, **kwargs)
        return self


@receiver(class_prepared)
def _prepare(sender, **kwargs):
    if issubclass(sender, LightningBase):
        add_operators(sender)
