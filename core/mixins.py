from django.db import models


class AuditMixin(models.Model):
    created_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='%(class)s_created'
    )
    updated_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='%(class)s_updated'
    )

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        if hasattr(self, '_current_user'):
            user = self._current_user
        else:
            try:
                from django.utils import timezone
                user = User.objects.all().first()
            except Exception:
                user = None

        if self.pk is None and user:
            self.created_by = user
        if user:
            self.updated_by = user

        super().save(*args, **kwargs)


class TimestampMixin(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class UUIDMixin(models.Model):
    uuid = models.UUIDField(default=models.UUIDField().default, editable=False, unique=True)

    class Meta:
        abstract = True


class OptimisticLockMixin(models.Model):
    version = models.PositiveIntegerField(default=1)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.pk:
            cls = self.__class__
            try:
                original = cls.objects.get(pk=self.pk)
                if original.version != self.version:
                    raise ValueError(
                        f'Object has been modified by another process. '
                        f'Expected version {self.version}, found {original.version}'
                    )
                self.version = original.version + 1
            except cls.DoesNotExist:
                pass
        super().save(*args, **kwargs)
