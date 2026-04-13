from django.db import models
from core.utils import generate_unique_slug


class Sport(models.Model):
    CATEGORY_CHOICES = (
        ('INDIVIDUAL', 'Individual'),
        ('TEAM', 'Team'),
        ('BOTH', 'Both'),
    )

    name = models.CharField(max_length=100, unique=True, db_index=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True, default='')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='BOTH')
    icon = models.ImageField(upload_to='sports/icons/', blank=True, null=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'sports'
        ordering = ['name']
        indexes = [
            models.Index(fields=['name', 'is_active']),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(Sport, self.name)
        super().save(*args, **kwargs)

    def on_post_save(self, created):
        from core.webhooks import WebhookManager
        WebhookManager.emit('sport.created' if created else 'sport.updated', {
            'sport_id': self.pk,
            'name': self.name,
        })
