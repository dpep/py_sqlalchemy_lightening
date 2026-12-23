from django.db.models import QuerySet
from pluckit import pluck
from rekey import rekey


class LightningQuerySet(QuerySet):
    def where(self, *args, **kwargs):
        if any(isinstance(arg, bool) for arg in args):
            # python's default comparison, eg. Person.some_method == 1
            raise TypeError(
                'where() got a bool: compare a model field, or use Q()'
            )

        filters = {}
        for field, value in kwargs.items():
            if isinstance(value, (list, tuple, set)):
                lookups, *_ = self.query.solve_lookup_type(field)
                if not lookups:
                    field += '__in'

            filters[field] = value

        return self.filter(*args, **filters)


    def limit(self, limit):
        return self[:limit]


    def pluck(self, handle):
        return pluck(self, handle)


    def rekey(self, key, handle=None):
        return rekey(self, key, handle)
