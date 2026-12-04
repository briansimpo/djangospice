
from pathlib import Path

from .registry import registry


class GeneratorManager:
    """Resolves and executes registered generators."""

    def __init__(self, generator_registry=None, project_root=None):
        self.registry = generator_registry or registry
        self.project_root = Path(project_root or Path.cwd()).resolve()

    def available(self):
        return self.registry.all()

    def get_generator(self, name):
        generator = self.registry.get(name)

        if generator is None:
            available = ", ".join(self.registry.names()) or "none registered"

            raise LookupError(
                f"Unknown generator '{name}'. "
                f"Available generators: {available}"
            )

        return generator

    def make(self, component, name, **options):
        generator_class = self.get_generator(component)

        generator = generator_class(
            project_root=self.project_root,
            name=name,
            **options,
        )

        return generator.generate()
