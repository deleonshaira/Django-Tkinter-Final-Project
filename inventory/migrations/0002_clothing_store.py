from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('inventory', '0001_initial'),
    ]

    operations = [
        migrations.RenameModel(old_name='Item', new_name='Product'),
        migrations.AddField(
            model_name='product',
            name='category',
            field=models.CharField(
                choices=[('tops', 'Tops'), ('bottoms', 'Bottoms'),
                         ('outerwear', 'Outerwear'), ('dresses', 'Dresses'),
                         ('footwear', 'Footwear'),
                         ('accessories', 'Accessories')],
                default='tops', max_length=20),
        ),
        migrations.AddField(
            model_name='product',
            name='size',
            field=models.CharField(
                choices=[('XS', 'XS'), ('S', 'S'), ('M', 'M'), ('L', 'L'),
                         ('XL', 'XL'), ('XXL', 'XXL'), ('FREE', 'Free Size')],
                default='M', max_length=4),
        ),
        migrations.AddField(
            model_name='product',
            name='color',
            field=models.CharField(default='Black', max_length=30),
        ),
        migrations.AddField(
            model_name='product',
            name='price',
            field=models.DecimalField(
                decimal_places=2, default=0, max_digits=8),
        ),
    ]
