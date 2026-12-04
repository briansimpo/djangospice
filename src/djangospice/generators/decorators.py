
from djangospice.generators.registry import registry


def register_generator(name, aliases=None):
    """Decorator for registering a generator class."""

    def decorator(generator):
        registry.register(
            name=name,
            generator=generator,
            aliases=aliases,
        )
        return generator

    return decorator
