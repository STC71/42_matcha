import unittest
from pathlib import Path

from jinja2 import Environment, FileSystemLoader


class TemplateSyntaxTests(unittest.TestCase):
    def test_profile_and_browse_templates_compile(self):
        environment = Environment(loader=FileSystemLoader("app/templates"))

        for path in Path("app/templates").rglob("*.html"):
            template = path.relative_to("app/templates").as_posix()
            with self.subTest(template=template):
                environment.get_template(template)

    def test_base_uses_the_compiled_local_tailwind_stylesheet(self):
        project_root = Path(__file__).parents[1]
        base_template = (project_root / "app/templates/base.html").read_text(
            encoding="utf-8"
        )
        stylesheet = (
            project_root / "app/static/css/tailwind.css"
        ).read_text(encoding="utf-8")

        self.assertNotIn("cdn.tailwindcss.com", base_template)
        self.assertIn("css/tailwind.css", base_template)
        self.assertIn(".bg-gray-50", stylesheet)
        self.assertIn(".text-matcha-700", stylesheet)


if __name__ == "__main__":
    unittest.main()
