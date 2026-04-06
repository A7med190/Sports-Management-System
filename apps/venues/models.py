from django.db import models
from django.conf import settings
from core.utils import generate_unique_slug


class Venue(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, blank=True, default='')
    country = models.CharField(max_length=100, default='Unknown')
    postal_code = models.CharField(max_length=20, blank=True, default='')
    capacity = models.PositiveIntegerField()
    latitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    facilities = models.JSONField(default=list, blank=True)
    description = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='venues_created')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'venues'
        ordering = ['name']
        indexes = [
            models.Index(fields=['city', 'country']),
            models.Index(fields=['is_active']),
        ]

    def __str__(self):
        return f'{self.name} - {self.city}'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(Venue, self.name)
        super().save(*args, **kwargs)


class VenueImage(models.Model):
    venue = models.ForeignKey(Venue, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='venues/images/')
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'venue_images'
        ordering = ['-is_primary', '-created_at']

    def __str__(self):
        return f'Image for {self.venue.name}'

    def save(self, *args, **kwargs):
        if self.is_primary:
            VenueImage.objects.filter(venue=self.venue, is_primary=True).update(is_primary=False)
        super().save(*args, **kwargs)
