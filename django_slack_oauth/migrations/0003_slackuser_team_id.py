# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import models, migrations
from django_slack_oauth.modoels import SlackUser


def populate_team_id(apps, schema_editor):
    for slackuser in SlackUser.objects.all():
        try:
            slackuser.team_id = slackuser.extras['team_id']
            slackuser.save()
        except:
            pass



class Migration(migrations.Migration):

    dependencies = [
        ('django_slack_oauth', '0002_slackuser_extras'),
    ]

    operations = [
        migrations.AddField(
            model_name='slackuser',
            name='team_id',
            field=models.CharField(max_length=32, null=True),
        ),
        migrations.AlterUniqueTogether(
            name='slackuser',
            unique_together=set([('slacker', 'team_id')])
        ),
        migrations.RunPython(populate_team_id)
    ]
