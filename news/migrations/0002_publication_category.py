from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("news", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="publication",
            name="category",
            field=models.CharField(
                default="Без категории", max_length=80, verbose_name="Категория",
            ),
        ),
    ]
