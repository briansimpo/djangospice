
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "$repository_name"
version = "$plugin_version"
description = "$plugin_description"
authors = [
    { name = "$plugin_author", email = "$plugin_author_email" }
]
license = { text = "$plugin_license" }
requires-python = ">=$python_version"

dependencies = [
    "Django>=6.0",
]

[tool.hatch.build.targets.wheel]
packages = ["$package_directory"]
