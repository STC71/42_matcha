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


if __name__ == "__main__":
    unittest.main()
