from rest_framework import serializers

from instaband import models


class Instaband(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = models.Instaband
        fields = [
            'pk',
            'name',
            'slug',
        ]
