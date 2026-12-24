from django.db import models

from sql_lightning.django import LightningBase, LightningQuerySet


class Food(LightningBase):
    name = models.CharField(max_length=20)


class Person(LightningBase):
    name = models.CharField(max_length=20, null=True)
    nickname = models.CharField(max_length=20, null=True)
    food = models.ForeignKey(Food, models.CASCADE, null=True, related_name='fans')


class Student(Person):
    gpa = models.FloatField()


class PetManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(adopted=True)


class Pet(LightningBase):
    name = models.CharField(max_length=20)
    adopted = models.BooleanField(default=True)

    objects = PetManager.from_queryset(LightningQuerySet)()


class Plain(models.Model):
    name = models.CharField(max_length=20)
