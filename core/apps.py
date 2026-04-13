from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'

    def ready(self):
        from core.signals import post_save_handler, pre_save_handler, post_delete_handler, pre_delete_handler
        from core.shutdown import setup_signal_handlers
        
        setup_signal_handlers()
        
        import logging
        logger = logging.getLogger(__name__)
        logger.info('Core app initialized with signals and shutdown handlers')
