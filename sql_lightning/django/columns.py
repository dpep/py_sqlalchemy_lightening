'''comparison operators for model fields, eg. Person.id != 1'''

from functools import cache

from django.db.models import F, Q
from django.db.models.fields.related_descriptors import (
    ForwardManyToOneDescriptor,
)
from django.db.models.query_utils import DeferredAttribute


class ColumnOperators:
    # defining __eq__ would otherwise make descriptors unhashable
    __hash__ = object.__hash__


    def __eq__(self, value):
        if value is None:
            return self._compare('isnull', True)
        return self._compare('exact', value)


    def __ne__(self, value):
        not_null = self._compare('isnull', False)
        if value is None:
            return not_null

        # Django's negation matches nulls, whereas SQL's != does not
        if isinstance(value, ColumnOperators):
            not_null &= value._compare('isnull', False)
        return ~(self == value) & not_null


    def __lt__(self, value):
        return self._compare('lt', value)


    def __le__(self, value):
        return self._compare('lte', value)


    def __gt__(self, value):
        return self._compare('gt', value)


    def __ge__(self, value):
        return self._compare('gte', value)


    def in_(self, values):
        return self._compare('in', values)


    def _compare(self, lookup, value):
        if isinstance(value, ColumnOperators):
            value = F(value.column_name)
        return Q(**{ f'{self.column_name}__{lookup}': value })


@cache
def _with_operators(descriptor_class):
    return type(descriptor_class.__name__, (ColumnOperators, descriptor_class), {})


def add_operators(model):
    '''upgrade a model's field descriptors'''
    for field in model._meta.local_concrete_fields:
        # a foreign key has two, eg. Pet.food and Pet.food_id
        for name in { field.name, field.attname }:
            descriptor = vars(model).get(name)
            if isinstance(descriptor, (DeferredAttribute, ForwardManyToOneDescriptor)):
                descriptor.column_name = name
                descriptor.__class__ = _with_operators(type(descriptor))
