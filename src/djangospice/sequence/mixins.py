from django.db import models,  router
from .manager import SequenceManager
from .fields import SequenceField


class SequenceModel(models.Model):

    seq_number = SequenceField(
        blank=True,
        null=True,
        db_index=True,
        editable=False,
    )
    
    objects = SequenceManager()
    
    class Meta:
        abstract = True


    """
    Abstract Django model providing fluent sequence utilities.

    Models inheriting from SequenceModel can declare one or more
    SequenceField fields.
    """

    # ---------------------------------------------------------
    # Sequence service
    # ---------------------------------------------------------

    @classmethod
    def sequence_service(cls, using=None):
        """
        Return a SequenceService for the selected database.
        """
        using = using or router.db_for_write(cls) or "default"
        
        from .service import SequenceService
        return SequenceService(using=using)

    # ---------------------------------------------------------
    # Allocation
    # ---------------------------------------------------------

    @classmethod
    def next_value(cls, name, *, scope=None, using=None):
        """
        Allocate the next value from a model sequence.
        """
        field = cls.sequence(name)

        if scope is None:
            scope = field.sequence_scope

        return cls.sequence_service(using).next_value(
            field.sequence_name,
            scope=scope,
        )

    @classmethod
    def next_values(
        cls,
        name,
        count,
        *,
        scope=None,
        using=None,
    ):
        """
        Allocate multiple values from a model sequence.
        """
        field = cls.sequence(name)

        if scope is None:
            scope = field.sequence_scope

        return cls.sequence_service(using).next_values(
            field.sequence_name,
            count,
            scope=scope,
        )

    @classmethod
    def current_value(cls, name, *, scope=None, using=None):
        """
        Retrieve the current value of a model sequence.
        """
        field = cls.sequence(name)

        if scope is None:
            scope = field.sequence_scope

        return cls.sequence_service(using).current_value(
            field.sequence_name,
            scope=scope,
        )

    # ---------------------------------------------------------
    # Instance allocation
    # ---------------------------------------------------------

    def allocate(self, name, *, using=None):
        """
        Allocate a value and assign it to this model instance.

        Existing values are preserved.
        """
        field = self.__class__.sequence(name)

        current = getattr(self, field.attname)

        if current is not None:
            return current

        using = (
            using
            or self._state.db
            or router.db_for_write(
                self.__class__,
                instance=self,
            )
            or "default"
        )

        value = self.__class__.sequence_service(
            using
        ).next_value(
            field.sequence_name,
            scope=field.sequence_scope,
        )

        setattr(self, field.attname, value)

        return value

    # ---------------------------------------------------------
    # Saving
    # ---------------------------------------------------------

    def save(self, *args, **kwargs):
        """
        Save the model while making the selected database alias
        available to SequenceField.pre_save().
        """
        using = kwargs.get("using")

        if using is None:
            using = self._state.db or router.db_for_write(
                self.__class__,
                instance=self,
            ) or "default"

        self._sequence_using = using

        try:
            return super().save(*args, **kwargs)
        finally:
            self.__dict__.pop("_sequence_using", None)
