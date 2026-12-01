# Baseline schema of lab5, including its notification table.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Source',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=80, verbose_name='Название канала')),
                ('link', models.URLField(max_length=300, unique=True, verbose_name='Ссылка на канал')),
            ],
            options={
                'verbose_name': 'Источник',
                'verbose_name_plural': 'Источники',
            },
        ),
        migrations.CreateModel(
            name='Publication',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('external_id', models.PositiveBigIntegerField(verbose_name='Номер публикации в Telegram')),
                ('title', models.CharField(max_length=160, verbose_name='Заголовок')),
                ('content_text', models.TextField(verbose_name='Текст новости')),
                ('indexed_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления')),
                ('source', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='publications', to='news.source', verbose_name='Источник')),
            ],
            options={
                'verbose_name': 'Публикация',
                'verbose_name_plural': 'Публикации',
                'ordering': ['-indexed_at', '-id'],
                'constraints': [models.UniqueConstraint(fields=('source', 'external_id'), name='unique_source_external_id')],
            },
        ),
        migrations.CreateModel(
            name='Notification',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('event_type', models.CharField(choices=[('publication_created', 'Публикация добавлена')], default='publication_created', max_length=32, verbose_name='Событие')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Время события')),
                ('read_at', models.DateTimeField(blank=True, null=True, verbose_name='Время прочтения')),
                ('publication', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='notification', to='news.publication', verbose_name='Публикация')),
            ],
            options={
                'verbose_name': 'Уведомление',
                'verbose_name_plural': 'Уведомления',
                'ordering': ['-created_at', '-id'],
            },
        ),
    ]
