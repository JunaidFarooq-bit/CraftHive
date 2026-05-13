from io import BytesIO

from django.core.files.base import ContentFile
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from PIL import Image, ImageOps


# ------------------------------------------------------------------ #
#  Image helpers
# ------------------------------------------------------------------ #

MAX_IMAGE_DIMENSIONS = (1200, 1200)
JPEG_QUALITY = 85


def _resize_image_field(image_field, max_size=MAX_IMAGE_DIMENSIONS, quality=JPEG_QUALITY):
    """
    Resize an ImageField in-place to at most ``max_size`` and re-encode
    as JPEG. Safe to call from a model.save(); no-op if the field is
    empty or the file cannot be opened (e.g. SVG, missing file).

    Returns True if the field was modified, False otherwise.
    """
    if not image_field:
        return False

    try:
        image_field.open('rb')
        img = Image.open(image_field)
    except (FileNotFoundError, OSError, AttributeError):
        return False

    # Respect EXIF rotation, drop alpha (JPEG doesn't support it).
    img = ImageOps.exif_transpose(img)
    if img.mode in ('RGBA', 'LA', 'P'):
        img = img.convert('RGB')

    if img.width <= max_size[0] and img.height <= max_size[1]:
        # Already small enough — leave the original file untouched.
        return False

    img.thumbnail(max_size, Image.LANCZOS)

    buf = BytesIO()
    img.save(buf, format='JPEG', quality=quality, optimize=True)
    buf.seek(0)

    # Replace the file content while keeping the same filename stem.
    name = image_field.name.rsplit('/', 1)[-1].rsplit('.', 1)[0] + '.jpg'
    image_field.save(name, ContentFile(buf.read()), save=False)
    return True


# ------------------------------------------------------------------ #
#  Category
# ------------------------------------------------------------------ #

class Category(models.Model):
    """Self-referential category supporting one level of subcategories."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    icon = models.CharField(
        max_length=40,
        blank=True,
        help_text='Optional Bootstrap Icon name (e.g. "bi-palette") used in category pills.',
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='children',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def __str__(self):
        if self.parent:
            return f'{self.parent.name} / {self.name}'
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


# ------------------------------------------------------------------ #
#  Product Manager
# ------------------------------------------------------------------ #

class ProductManager(models.Manager):
    def active(self):
        """Active products from verified artisans (public-facing queryset)."""
        return self.filter(is_active=True, artisan__is_verified=True)

    def for_artisan(self, artisan_profile):
        """All products (including inactive) for a specific artisan."""
        return self.filter(artisan=artisan_profile)


# ------------------------------------------------------------------ #
#  Product
# ------------------------------------------------------------------ #

class Product(models.Model):
    artisan = models.ForeignKey(
        'artisans.ArtisanProfile',
        on_delete=models.CASCADE,
        related_name='products',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='products',
    )

    title       = models.CharField(max_length=200, db_index=True)
    slug        = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    price       = models.DecimalField(max_digits=10, decimal_places=2)
    stock_quantity = models.PositiveIntegerField(default=0)

    image      = models.ImageField(upload_to='products/%Y/%m/', null=True, blank=True)
    is_active  = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProductManager()

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['artisan', 'is_active']),
            models.Index(fields=['category']),
            models.Index(fields=['-created_at']),
        ]
        verbose_name = 'Product'
        verbose_name_plural = 'Products'

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        # Auto-generate a unique slug from the title.
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug

        # Detect a freshly uploaded image and resize it before persisting.
        update_fields = kwargs.get('update_fields')
        should_process_image = self.image and (
            update_fields is None or 'image' in update_fields
        )

        super().save(*args, **kwargs)

        if should_process_image and _resize_image_field(self.image):
            # Save once more without recursing into image processing.
            super().save(update_fields=['image'])

    def get_absolute_url(self):
        return reverse('products:detail', kwargs={'slug': self.slug})

    @property
    def is_in_stock(self):
        return self.stock_quantity > 0

    @property
    def formatted_price(self):
        return f'PKR {self.price:,.0f}'
