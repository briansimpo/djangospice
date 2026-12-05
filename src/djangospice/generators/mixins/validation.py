class ValidateOptionsMixin:
    """Validate options used to generate related events and listeners."""

    @staticmethod
    def validate_related_options(generator, listener_name, event_name):
        if listener_name and generator != "event":
            raise ValueError(
                "--listener can only be used with the event generator."
            )

        if event_name and generator != "listener":
            raise ValueError(
                "--event can only be used with the listener generator."
            )

        if listener_name and event_name:
            raise ValueError("Use either --listener or --event, not both.")

        if listener_name and not listener_name.strip():
            raise ValueError("Listener name cannot be empty.")

        if event_name and not event_name.strip():
            raise ValueError("Event name cannot be empty.")
