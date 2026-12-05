
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Optional

from djangospice.core.formatting import verbose_case


@dataclass
class PluginConfig:
    name: str
    version: str
    author: str
    author_email: str
    license: str
    official: bool
    editable: bool
    output_dir: Path

    description: str = ""
    repo_name: Optional[str] = None
    pkg_name: Optional[str] = None

    @property
    def verbose_name(self):
        if not self.pkg_name:
            return verbose_case(self.name)

        return verbose_case(self.pkg_name)

    def to_dict(self) -> dict:
        data = asdict(self)

        for item in fields(self):
            value = data[item.name]

            if isinstance(value, Path):
                data[item.name] = str(value)

        return data

    @classmethod
    def from_dict(cls, data: dict):
        data = dict(data)

        if data.get("output_dir") is not None:
            data["output_dir"] = Path(data["output_dir"])

        return cls(**data)
