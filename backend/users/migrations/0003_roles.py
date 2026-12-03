import django.contrib.auth.models
from django.db import migrations, models


def assign_roles(apps, schema_editor):
    """Classify existing accounts: superuser -> admin, staff -> agent."""
    User = apps.get_model("users", "User")

    User.objects.filter(is_superuser=True).update(role="admin", customer=None)
    User.objects.filter(is_superuser=False, is_staff=True).update(
        role="agent", customer=None
    )
    User.objects.filter(is_superuser=False, is_staff=False).update(
        role="customer"
    )


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0002_user_customer'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='role',
            field=models.CharField(
                choices=[
                    ('customer', 'Customer'),
                    ('agent', 'Support agent'),
                    ('admin', 'Administrator'),
                ],
                default='customer',
                max_length=20,
            ),
        ),
        migrations.RunPython(assign_roles, migrations.RunPython.noop),
        migrations.CreateModel(
            name='CustomerAccount',
            fields=[],
            options={
                'verbose_name': 'customer account',
                'verbose_name_plural': 'Customer accounts (subscribers)',
                'proxy': True,
                'indexes': [],
                'constraints': [],
            },
            bases=('users.user',),
            managers=[
                ('objects', django.contrib.auth.models.UserManager()),
            ],
        ),
        migrations.CreateModel(
            name='SupportAgent',
            fields=[],
            options={
                'verbose_name': 'support agent',
                'verbose_name_plural': 'Support agents (customer service staff)',
                'proxy': True,
                'indexes': [],
                'constraints': [],
            },
            bases=('users.user',),
            managers=[
                ('objects', django.contrib.auth.models.UserManager()),
            ],
        ),
    ]
