from django.db import migrations

class Migration(migrations.Migration):
    dependencies = [('garden', '0002_seed_catalog')]
    operations = [migrations.DeleteModel(name='WishSupport'), migrations.DeleteModel(name='Wish')]
