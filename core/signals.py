import logging
from django.db.models.signals import post_save, pre_save, post_delete, pre_delete
from django.dispatch import receiver

logger = logging.getLogger(__name__)


class SignalHandlers:
    @staticmethod
    def get_model_signal(sender, model_name: str):
        return {
            'User': 'apps.users.models',
            'Profile': 'apps.users.models',
            'Sport': 'apps.sports.models',
            'Event': 'apps.events.models',
            'EventImage': 'apps.events.models',
            'Category': 'apps.events.models',
            'Venue': 'apps.venues.models',
            'VenueImage': 'apps.venues.models',
            'Team': 'apps.teams.models',
            'TeamMember': 'apps.teams.models',
            'Registration': 'apps.registrations.models',
            'Match': 'apps.matches.models',
            'Bracket': 'apps.matches.models',
            'Payment': 'apps.payments.models',
            'Notification': 'apps.notifications.models',
        }.get(model_name)


@receiver(pre_save)
def pre_save_handler(sender, instance, **kwargs):
    model_name = sender.__name__
    if instance.pk:
        try:
            old_instance = sender.objects.get(pk=instance.pk)
            instance._pre_save_instance = old_instance
        except sender.DoesNotExist:
            instance._pre_save_instance = None
    else:
        instance._pre_save_instance = None
    logger.debug(f'Pre-save signal: {model_name}')


@receiver(post_save)
def post_save_handler(sender, instance, created, **kwargs):
    model_name = sender.__name__
    action = 'created' if created else 'updated'
    logger.info(f'{model_name} {action}: {instance.pk}')

    if hasattr(instance, 'on_post_save'):
        instance.on_post_save(created)


@receiver(pre_delete)
def pre_delete_handler(sender, instance, **kwargs):
    model_name = sender.__name__
    logger.info(f'Pre-delete signal: {model_name} - {instance.pk}')

    if hasattr(instance, 'on_pre_delete'):
        instance.on_pre_delete()


@receiver(post_delete)
def post_delete_handler(sender, instance, **kwargs):
    model_name = sender.__name__
    logger.info(f'Post-delete signal: {model_name} - {instance.pk}')

    if hasattr(instance, 'on_post_delete'):
        instance.on_post_delete()
