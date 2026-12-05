from djangospice.core.formatting import safe_path

from .generator import Generator


class ModuleGenerator(Generator):

    module_directory = None
    apps_directory = "apps"

    def output_directory(self):
        apps_root = safe_path(self.project_root, self.apps_directory)
        
        if self.custom_path:
            base = safe_path(self.project_root, self.custom_path)
        elif self.app:
            base = safe_path(apps_root, self.app)
        else:
            base = safe_path(apps_root)

        if self.module_directory:
            base = safe_path(base, self.module_directory)

        return base

    def build_content(self):
        """
        Render the module's source content.
        """
        return self.render_template()

    def generate(self):
        """
        Prepare the Python module without writing it.
        """
        content = self.build_content()

        filename = f"{self.file_name}.py"

        target = self.output_file(filename)

        self.prepare_file(
            filename,
            content,
        )

        return self.result([target])
