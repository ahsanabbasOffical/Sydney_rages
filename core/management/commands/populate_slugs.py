from django.core.management.base import BaseCommand
from django.utils.text import slugify
from core.models import Product

class Command(BaseCommand):
    help = 'Populate slug field for products without slugs'

    def handle(self, *args, **options):
        products_updated = 0
        products = Product.objects.filter(slug='')
        
        for product in products:
            slug = slugify(product.name)
            
            # Ensure unique slug
            count = 1
            original_slug = slug
            while Product.objects.filter(slug=slug).exclude(pk=product.pk).exists():
                slug = f"{original_slug}-{count}"
                count += 1
            
            product.slug = slug
            product.save()
            products_updated += 1
            self.stdout.write(f"Updated: {product.name} -> {slug}")
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully updated {products_updated} products')
        )
