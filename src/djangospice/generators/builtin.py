from typing import Any

from .generator import Generator
from .module import ModuleGenerator
from .app import AppGenerator as BaseAppGenerator
from .mixins import TemplateScaffoldMixin, NamespacedTemplateMixin, ModelBindingMixin
from .decorators import register_generator
from .utils import safe_path



@register_generator("app")
class AppGenerator(BaseAppGenerator):
    """Generate a complete Djangospice application structure."""


@register_generator("widget")
class WidgetGenerator(NamespacedTemplateMixin, TemplateScaffoldMixin, ModuleGenerator):
    """Generate a Djangospice widget and its optional HTML template."""

    generator_name = "widget"
    description = "Create a Djangospice widget."

    module_directory = "widgets"
    template_directory = "widget"
    default_template = "widget.py.tpl"

    companion_template = "widget.html.tpl"
    template_subdirectory = "widgets"


@register_generator("component")
class ComponentGenerator(NamespacedTemplateMixin, TemplateScaffoldMixin, ModuleGenerator):
    """Generate a Djangospice component and its optional HTML template."""

    generator_name = "component"
    description = "Create a Djangospice component."

    module_directory = "components"
    template_directory = "component"
    default_template = "component.py.tpl"

    companion_template = "component.html.tpl"
    template_subdirectory = "components"


@register_generator("view")
class ViewGenerator(NamespacedTemplateMixin, TemplateScaffoldMixin, ModuleGenerator):
    """Generate a Djangospice view and its optional HTML template."""

    generator_name = "view"
    description = "Create a Djangospice view."

    module_directory = "views"
    template_directory = "view"
    default_template = "view.py.tpl"

    companion_template = "view.html.tpl"
    template_subdirectory = "views"


@register_generator("event")
class EventGenerator(ModuleGenerator):
    """Generate a Djangospice event."""

    generator_name = "event"
    description = "Create a Djangospice event."

    module_directory = "events"
    template_directory = "event"
    default_template = "event.py.tpl"


@register_generator("listener")
class ListenerGenerator(ModuleGenerator):
    """Generate a Djangospice event listener."""

    generator_name = "listener"
    description = "Create a Djangospice event listener."

    module_directory = "listeners"
    template_directory = "listener"
    default_template = "listener.py.tpl"

    
    def context(self):
        """Build the listener template context."""

        context = super().context()
        event_name = self.options.get("event")
       
      

        if event_name:
            from .utils import to_pascal_case, to_snake_case

            event_class = to_pascal_case(event_name)
            event_file = to_snake_case(event_name)
            app_name = to_snake_case(self.app)

            context.update({
                "event_class": event_class,
                "event_file": event_file,
                "has_event": True,
                "event_import": (
                    f"from apps.{app_name}.events.{event_file} "
                    f"import {event_class}"
                    if self.app
                    else f"from events.{event_file} import {event_class}"
                ),
                "listener_decorator": f"@listen({event_class})",
            })
        else:
            context.update({
                "event_class": Any,
                "event_file": "",
                "has_event": False,
                "event_import": "",
                "listener_decorator": "",
            })

        return context


@register_generator("job")
class JobGenerator(ModuleGenerator):
    """Generate a Djangospice background job."""

    generator_name = "job"
    description = "Create a Djangospice job."

    module_directory = "jobs"
    template_directory = "job"
    default_template = "job.py.tpl"


@register_generator("notification")
class NotificationGenerator(ModuleGenerator):
    """Generate a Djangospice notification."""

    generator_name = "notification"
    description = "Create a Djangospice notification."

    module_directory = "notifications"
    template_directory = "notification"
    default_template = "notification.py.tpl"


@register_generator("mail")
class MailableGenerator(ModuleGenerator):
    """Generate a Djangospice mailable and its optional HTML template."""

    generator_name = "mail"
    description = "Create a Djangospice mailable."

    module_directory = "mails"
    template_directory = "mailable"
    default_template = "mailable.py.tpl"
    template_subdirectory = "mails"


@register_generator("model")
class ModelGenerator(ModuleGenerator):
    """Generate a Django model."""

    generator_name = "model"
    description = "Create a Djangospice model."

    module_directory = "models"
    template_directory = "model"
    default_template = "model.py.tpl"


@register_generator("form")
class FormGenerator(ModelBindingMixin, ModuleGenerator):
    """Generate a Djangospice form."""

    generator_name = "form"
    description = "Create a Djangospice form."

    module_directory = "forms"
    template_directory = "form"
    default_template = "form.py.tpl"


@register_generator("table")
class TableGenerator(ModelBindingMixin, ModuleGenerator):
    """Generate a Djangospice table."""

    generator_name = "table"
    description = "Create a Djangospice table."

    module_directory = "tables"
    template_directory = "table"
    default_template = "table.py.tpl"


@register_generator("table_widget")
class TableWidgetGenerator(ModelBindingMixin, ModuleGenerator):
    """Generate a Djangospice table widget."""

    generator_name = "table_widget"
    description = "Create a Djangospice table widget."

    module_directory = "widgets"
    template_directory = "table_widget"
    default_template = "table_widget.py.tpl"


@register_generator("filter")
class FilterGenerator(ModelBindingMixin, ModuleGenerator):
    """Generate a Djangospice filter."""

    generator_name = "filter"
    description = "Create a Djangospice filter."

    module_directory = "filters"
    template_directory = "filter"
    default_template = "filter.py.tpl"


@register_generator("schedule")
class ScheduleGenerator(Generator):
    """
    Create an application's schedule registration module
    only when it does not already exist.
    """

    generator_name = "schedule"
    description = "Create an application's schedule registration module."

    template_directory = "schedule"
    default_template = "schedule/schedule.py.tpl"

    def generate(self):

        if not self.app:
            raise ValueError(
                "An application is required to generate a schedule module."
            )

        output_path = safe_path(
            self.project_root,
            "apps",
            self.app,
            "schedule.py",
        )

        # Incremental adoption: never overwrite an existing module.
        if output_path.exists():
            return self.result([])

        self.prepare_artifact(
            output_path,
            self.render_template(self.default_template),
        )

        return self.result([output_path])

