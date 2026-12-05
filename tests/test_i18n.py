import re
import unittest
from pathlib import Path

from app import create_app
from app.i18n import (
    LANGUAGES,
    PAGE_TRANSLATIONS,
    PROFILE_KEYS,
    PROFILE_TRANSLATION_MAPS,
    TRANSLATIONS,
    current_direction,
    translate,
)


class LanguagePreferenceTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.app.config["WTF_CSRF_ENABLED"] = False
        self.client = self.app.test_client()

    def test_all_requested_languages_are_available(self):
        self.assertEqual(
            set(LANGUAGES),
            {"en", "es", "fr", "de", "pt", "it", "uk", "ja", "ko", "ar"},
        )

    def test_language_selection_persists_and_redirects_to_local_path(self):
        response = self.client.post(
            "/language",
            data={"language": "es", "next": "/auth/login"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/auth/login")
        with self.client.session_transaction() as user_session:
            self.assertEqual(user_session["language"], "es")

    def test_language_selection_does_not_allow_external_redirects(self):
        response = self.client.post(
            "/language",
            data={"language": "fr", "next": "https://example.invalid/"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")

    def test_unsupported_language_is_rejected(self):
        response = self.client.post(
            "/language",
            data={"language": "xx", "next": "/auth/login"},
        )

        self.assertEqual(response.status_code, 400)

    def test_login_page_uses_saved_language(self):
        with self.client.session_transaction() as user_session:
            user_session["language"] = "es"

        response = self.client.get("/auth/login")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'lang="es"', response.data)
        self.assertIn("Iniciar sesión".encode(), response.data)

    def test_base_template_exposes_tea_favicon(self):
        response = self.client.get("/auth/login")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'/static/favicon.svg', response.data)

    def test_authenticated_navigation_is_grouped_and_shows_username(self):
        from flask import render_template, session

        with self.app.test_request_context("/"):
            session["user_id"] = 12
            session["username"] = "sternero"
            session["language"] = "es"
            html = render_template("base.html")

        self.assertIn("Sugerencias", html)
        self.assertIn("Mensajes", html)
        self.assertIn("@sternero", html)
        self.assertIn("Cerrar sesión", html)
        self.assertEqual(html.count('data-nav-menu name="matcha-primary-navigation"'), 4)

    def test_arabic_uses_right_to_left_direction(self):
        with self.app.test_request_context("/"):
            from flask import session

            session["language"] = "ar"
            self.assertEqual(current_direction(), "rtl")
            self.assertEqual(translate("Login"), "تسجيل الدخول")

    def test_literal_ui_strings_are_cataloged_for_every_language(self):
        app_path = Path(__file__).parents[1] / "app"
        literal_messages = set()
        for path in app_path.rglob("*"):
            if path.suffix not in {".html", ".py", ".js"}:
                continue
            text = path.read_text(encoding="utf-8")
            literal_messages.update(
                match.group(2)
                for match in re.finditer(r"""_\(\s*(['"])(.*?)\1\s*\)""", text, re.S)
            )

        source_messages = (
            set(TRANSLATIONS["es"])
            | set(PAGE_TRANSLATIONS["es"])
            | set(PROFILE_KEYS)
        )
        self.assertLessEqual(literal_messages, source_messages)

        for language in set(LANGUAGES) - {"en"}:
            translated_messages = (
                set(TRANSLATIONS.get(language, {}))
                | set(PAGE_TRANSLATIONS.get(language, {}))
                | set(PROFILE_TRANSLATION_MAPS.get(language, {}))
            )
            with self.subTest(language=language):
                self.assertLessEqual(literal_messages, translated_messages)


if __name__ == "__main__":
    unittest.main()
