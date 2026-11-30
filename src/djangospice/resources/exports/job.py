
from typing import Any

from django.core.files.storage import default_storage

from djangospice.core.payload import Payload
from djangospice.queues import Queueable, Reportable
from djangospice.resources import BaseResource

from .service import ExportService


class ExportJob(Queueable, Reportable):
    """Background job for heavy-duty resource exports."""

    export_dir = "exports"

    def __init__(self, *, resource: BaseResource, user_id: str, rename_file: bool = False, **queueable_kwargs: Any) -> None:

        super().__init__(user_id=user_id, **queueable_kwargs)

        self.resource = resource
        self.rename_file = rename_file

    def handle(self) -> dict[str, Any]:
        """Execute the resource export."""

        self.progress(current=10, total=100, message="Initializing export...")

        # Initialize exporter
        export_service = ExportService(self.resource)

        self.progress(current=20, total=100, message="Generating dataset...")

        # Generate and store export
        file_path = export_service.save(
            folder_path=self.export_dir,
            use_uuid=self.rename_file,
        )

        self.progress(current=100, total=100, message="Export complete.")

        file_url = default_storage.url(file_path)

        return Payload(file_url=file_url, message="Export completed successfully.").to_dict()
