from djangospice.widget import Widget, widget

@widget
class ${class_name}(Widget):
    """${class_name} widget implementation."""

    def get_skeleton(self):
        return super().get_skeleton()

    def get_context(self, **kwargs):
        return super().get_context(**kwargs)