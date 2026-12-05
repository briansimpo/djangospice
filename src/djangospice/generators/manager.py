from pathlib import Path

from .mixins.model_dependency import ModelDependencyMixin
from .mixins.preparation import PreparationMixin
from .mixins.validation import ValidateOptionsMixin
from .mixins.results import ResultMixin
from .mixins.transaction import TransactionMixin

from .conf import MODEL_GENERATORS


class GeneratorManager(
    ModelDependencyMixin,
    ValidateOptionsMixin,
    PreparationMixin,
    TransactionMixin,
    ResultMixin,
):
    """
    Coordinate generator execution.

    Generators prepare artifacts; the manager validates and commits them.
    Related generators and model dependencies are committed as one
    filesystem transaction.
    """

    def __init__(self, project_root=None):
        self.project_root = Path(project_root or Path.cwd()).resolve()

    def generate(self, generator, name, **options):
        generator = generator.lower()

        listener_name = options.pop("listener", None)
        event_name = options.pop("event", None)

        self.validate_related_options(
            generator,
            listener_name,
            event_name,
        )

        if generator == "event" and listener_name:
            return self._generate_pair(
                first_generator="event",
                first_name=name,
                second_generator="listener",
                second_name=listener_name,
                second_options={"event": name},
                options=options,
            )

        if generator == "listener" and event_name:
            return self._generate_pair(
                first_generator="event",
                first_name=event_name,
                second_generator="listener",
                second_name=name,
                second_options={"event": event_name},
                options=options,
            )

        if generator in MODEL_GENERATORS:
            return self._generate_with_model(
                generator=generator,
                name=name,
                options=options,
            )

        return self._generate_one(
            generator=generator,
            name=name,
            options=options,
        )

    def _generate_one(self, generator, name, options):
        prepared = self._prepare_generator(generator, name, options)

        if options.get("dry_run"):
            return prepared["result"]

        self._validate_prepared([prepared], options)
        self._commit_all([prepared])

        return prepared["result"]

    def _generate_pair(
        self,
        first_generator,
        first_name,
        second_generator,
        second_name,
        second_options,
        options,
    ):
        first = self._prepare_generator(first_generator, first_name, options)
        second = self._prepare_generator(
            second_generator,
            second_name,
            {
                **options,
                **second_options,
            },
        )

        prepared = [first, second]

        if options.get("dry_run"):
            return self._combine_results(
                *(item["result"] for item in prepared)
            )

        self._validate_prepared(prepared, options)
        self._commit_all(prepared)

        return self._combine_results(
            *(item["result"] for item in prepared)
        )
