from django.db.models.signals import post_save, pre_save, post_delete, pre_delete
from django.dispatch import receiver
from apps.teams.models import Team
from apps.events.models import Event


@receiver(pre_save)
def pre_save_handler(sender, **kwargs):
    pass


@receiver(post_save)
def post_save_handler(sender, **kwargs):
    pass


@receiver(pre_delete)
def pre_delete_handler(sender, **kwargs):
    pass


@receiver(post_delete)
def post_delete_handler(sender, **kwargs):
    pass