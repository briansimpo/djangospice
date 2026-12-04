
from django.apps import apps
from django.core.checks import register, Tags

from .validation import validate_sequence_names


@register(Tags.models)
def check_sequence_names(app_configs, **kwargs):
    """
    Validate sequence names during Django system checks.
    """
    if app_configs is None:
        models = apps.get_models()
    else:
        models = (
            model
            for app_config in app_configs
            for model in app_config.get_models()
        )

    return validate_sequence_names(models)
