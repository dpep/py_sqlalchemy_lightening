from django.core.checks import run_checks
from django.core.exceptions import FieldError
from django.db.migrations.state import ModelState
from django.db.models import Model, Q, QuerySet
from django.test import TestCase

from .models import Food, Person, Pet


class BasicTest(TestCase):
    def setUp(self):
        self.taco = Food(name='taco').save()
        self.dp = Person(name='dpepper', food=self.taco).save()
        self.jp = Person(name='josh').save()


    def test_properties(self):
        self.assertEqual([ self.dp, self.jp ], Person.all)
        self.assertEqual(self.dp, Person.first)
        self.assertEqual(2, Person.count)


    def test_get(self):
        self.assertEqual(self.dp, Person.get(self.dp.id))
        self.assertEqual(self.dp, Person.get(str(self.dp.id)))
        self.assertIsNone(Person.get(99))

        with self.assertRaises(TypeError):
            Person.get(None)


    def test_multiget(self):
        ids = { self.dp.id: 1, self.jp.id: 2 }

        self.assertEqual([ self.dp, self.jp ], Person.get(list(ids)))
        self.assertEqual([ self.dp, self.jp ], Person.get(set(ids)))
        self.assertEqual([ self.dp, self.jp ], Person.get(ids.keys()))
        self.assertEqual([ self.dp ], Person.get([ self.dp.id, 99 ]))
        self.assertEqual([], Person.get([]))


    def test_where(self):
        self.assertIsInstance(Person.where(), QuerySet)

        self.assertEqual(self.dp, Person.where(name='dpepper').get())
        self.assertEqual(self.dp, Person.where(Q(name='dpepper')).get())
        self.assertEqual(self.dp, Person.where(name__startswith='dp').get())
        self.assertEqual(self.jp, Person.where(food=None).get())
        self.assertFalse(Person.where(id=self.jp.id, name='dpepper').exists())

        with self.assertRaises(FieldError):
            Person.where(bogus=[ 1 ])


    def test_where_list(self):
        self.assertEqual(2, Person.where(name=[ 'dpepper', 'josh' ]).count())
        self.assertEqual(self.dp, Person.where(food__name=[ 'taco' ]).get())

        # explicit lookups are left alone
        self.assertEqual(self.dp, Person.where(name__in=[ 'dpepper' ]).get())
        self.assertEqual(2, Person.where(id__range=(0, 99)).count())


    def test_where_chain(self):
        self.assertEqual(
            self.dp,
            Person.where(name=[ 'dpepper', 'josh' ]).where(food=self.taco).get()
        )
        self.assertEqual([ self.dp ], list(self.taco.fans.where(name='dpepper')))


    def test_limit(self):
        self.assertEqual([ self.dp ], list(Person.limit(1)))
        self.assertEqual([ self.jp ], list(Person.where(name='josh').limit(5)))


    def test_pluck(self):
        self.assertEqual([ 'dpepper', 'josh' ], Person.all.pluck('name'))
        self.assertEqual([ 'dpepper' ], Person.limit(1).pluck('name'))
        self.assertEqual([ 'josh' ], Person.get([ self.jp.id ]).pluck('name'))


    def test_rekey(self):
        names = { self.dp.id: 'dpepper', self.jp.id: 'josh' }

        self.assertEqual(names, Person.all.rekey('id', 'name'))
        self.assertEqual(names, Person.where().rekey('id', 'name'))
        self.assertEqual({ 'josh': self.jp }, Person.where(name='josh').rekey('name'))


    def test_save(self):
        mara = Person(name='mara')
        self.assertIs(mara, mara.save())
        self.assertEqual(mara, Person.get(mara.id))

        mara.name = 'Mara'
        mara.nickname = 'M'
        mara.save(update_fields=[ 'name' ])
        mara.refresh_from_db()
        self.assertEqual(('Mara', None), (mara.name, mara.nickname))


    def test_custom_manager(self):
        rex = Pet(name='rex').save()
        Pet(name='rex', adopted=False).save()

        self.assertEqual([ rex ], Pet.all)
        self.assertEqual(rex, Pet.where(name='rex').get())


    def test_django_integration(self):
        self.assertEqual([], run_checks())

        # adopting LightningBase doesn't need a migration
        state = ModelState.from_model(Food)
        self.assertEqual((Model,), state.bases)
        self.assertEqual([], state.managers)
