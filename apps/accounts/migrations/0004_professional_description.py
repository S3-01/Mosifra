from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0003_user_deactivated_at_user_deactivation_reason_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='professional',
            name='description',
            field=models.TextField(blank=True, default=''),
        ),
    ]
