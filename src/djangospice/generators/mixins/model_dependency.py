from djangospice.generators.utils import to_pascal_case, to_snake_case


class ModelDependencyMixin:
    """Generate a model before a form, table or filter when it is missing."""

    def _generate_with_model(self, generator, name, options):
        model = options.get("model")

        if not model or not isinstance(model, str):
            raise ValueError(f"The {generator} generator requires a model.")

        model = model.strip()
        if not model:
            raise ValueError("Model name cannot be empty.")

        if "." in model:
            model_app, model_name = model.rsplit(".", 1)
        else:
            model_app = options.get("app")
            model_name = model

        if not model_app:
            raise ValueError(
                f"An application is required to resolve model '{model}'."
            )

        model_app = to_snake_case(model_app)
        model_name = to_pascal_case(model_name)
        model_file = to_snake_case(model_name)

        model_path = (
            self.project_root
            / "apps"
            / model_app
            / "models"
            / f"{model_file}.py"
        ).resolve()

        if model_path.is_file():
            return self._generate_one(
                generator=generator,
                name=name,
                options=options,
            )

        model_options = {
            "app": model_app,
            "dry_run": options.get("dry_run", False),
            "force": options.get("force", False),
        }

        model_prepared = self._prepare_generator(
            generator="model",
            name=model_name,
            options=model_options,
        )

        if not any(
            artifact["path"] == model_path
            for artifact in model_prepared["artifacts"]
        ):
            raise ValueError(
                "The model generator did not prepare the expected model file: "
                f"{model_path}"
            )

        component_prepared = self._prepare_generator(
            generator=generator,
            name=name,
            options=options,
        )

        prepared = [model_prepared, component_prepared]

        if options.get("dry_run"):
            return self._combine_results(
                *(item["result"] for item in prepared)
            )

        self._validate_prepared(prepared, options)
        self._commit_all(prepared)

        return self._combine_results(
            *(item["result"] for item in prepared)
        )
