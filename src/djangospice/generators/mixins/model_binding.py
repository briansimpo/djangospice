from djangospice.core.formatting import pascal_case, snake_case


class ModelBindingMixin:
    """Adds model binding to generators that require a model."""

    def context(self):
        context = super().context()

        model = self.options.get("model")

        if not model:
            raise ValueError(
                f"A model is required for {self.generator_name}. "
                "Use --model ModelName."
            )

        if "." in model:
            app_name, model_name = model.rsplit(".", 1)
        else:
            app_name = self.app
            model_name = model

        if not app_name:
            raise ValueError(
                f"An application is required to resolve model '{model}'."
            )

        app_name = snake_case(app_name)
        model_class = pascal_case(model_name)

        context.update({
            "model_class": model_class,
            "model_file": snake_case(model_name),
            "model_import": (
                f"from apps.{app_name}.models.{snake_case(model_name)} "
                f"import {model_class}"
            ),
        })

        return context