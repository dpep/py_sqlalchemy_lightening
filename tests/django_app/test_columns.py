from django.db.models import Q
from django.test import TestCase

from .models import Food, Person, Plain, Student


class ColumnsTest(TestCase):
    def setUp(self):
        self.taco = Food(name='taco').save()
        self.dp = Person(name='dpepper', nickname='dp', food=self.taco).save()
        self.josh = Person(name='josh', nickname='josh').save()
        self.nameless = Person().save()


    def assertWhere(self, expected, *args, **kwargs):
        self.assertCountEqual(expected, Person.where(*args, **kwargs))


    def test_equality(self):
        self.assertWhere([ self.dp ], Person.name == 'dpepper')
        self.assertWhere([ self.josh ], Person.id != self.dp.id, name='josh')


    def test_null(self):
        self.assertWhere([ self.nameless ], Person.name == None)
        self.assertWhere([ self.dp, self.josh ], Person.name != None)

        # rows with a null are excluded
        self.assertWhere([ self.josh ], Person.name != 'dpepper')


    def test_ordering(self):
        first, second, third = Person.all.pluck('id')

        self.assertWhere([ self.dp ], Person.id < second)
        self.assertWhere([ self.dp, self.josh ], Person.id <= second)
        self.assertWhere([ self.nameless ], Person.id > second)
        self.assertWhere([ self.josh, self.nameless ], Person.id >= second)


    def test_in(self):
        self.assertWhere([ self.dp ], Person.name.in_([ 'dpepper', 'mara' ]))


    def test_combining(self):
        self.assertWhere(
            [ self.dp, self.josh ],
            (Person.name == 'dpepper') | (Person.name == 'josh')
        )
        self.assertWhere(
            [ self.josh ],
            (Person.id > self.dp.id) & Q(name__isnull=False)
        )


    def test_columns(self):
        self.assertWhere([ self.josh ], Person.name == Person.nickname)
        self.assertWhere([ self.dp ], Person.name != Person.nickname)


    def test_foreign_key(self):
        self.assertWhere([ self.dp ], Person.food == self.taco)
        self.assertWhere([ self.dp ], Person.food_id == self.taco.id)
        self.assertWhere([], Person.food != self.taco)
        self.assertWhere([ self.josh, self.nameless ], Person.food == None)


    def test_inheritance(self):
        mara = Student(name='mara', gpa=4.0).save()

        self.assertEqual(mara, Student.where(Student.gpa > 3).get())
        self.assertEqual(mara, Student.where(Student.name == 'mara').get())


    def test_not_a_column(self):
        with self.assertRaises(TypeError):
            Person.where(Person.save == 1)


    def test_descriptors_still_work(self):
        # foreign key and object stay in sync
        self.josh.food_id = self.taco.id
        self.assertEqual(self.taco, self.josh.food)

        # deferred loading
        self.assertEqual('dpepper', Person.objects.only('id').first().name)

        # models without LightningBase are unaffected
        self.assertIs(False, Plain.name == 'dpepper')

        hash(Person.name)
