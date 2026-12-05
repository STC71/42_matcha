import unittest

from jinja2 import Environment, FileSystemLoader


class TemplateSyntaxTests(unittest.TestCase):
    def test_profile_and_browse_templates_compile(self):
        environment = Environment(loader=FileSystemLoader("app/templates"))

        for template in (
            "auth/login.html",
            "profile/me.html",
            "profile/view.html",
            "profile/blocked.html",
            "profile/visits.html",
            "browse/suggestions.html",
            "browse/search.html",
            "browse/likes.html",
            "browse/map.html",
            "notifications/inbox.html",
            "chat/inbox.html",
            "chat/conversation.html",
            "dates/index.html",
            "dates/propose.html",
            "browse/_filters.html",
            "browse/_profile_cards.html",
            "browse/_pagination.html",
        ):
            with self.subTest(template=template):
                environment.get_template(template)


if __name__ == "__main__":
    unittest.main()
