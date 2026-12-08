import csv
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from werkzeug.security import check_password_hash, generate_password_hash

import seed
from app import LIVE_MODULES, MODULES, app, permission_required


@app.get("/_test_permission/<module>/<action>")
def test_permission(module, action):
    # A real route would use its fixed module and action in the same way.
    if module not in MODULES or action not in {"read", "write", "approve"}:
        return "", 404
    return permission_required(module, action)(lambda: "allowed")()


class AuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.database = Path(cls.directory.name) / "test.db"
        seed.seed(cls.database)
        cls.old_database = app.config["DATABASE"]
        app.config.update(TESTING=True, DATABASE=cls.database)
        password_hash = generate_password_hash("test-password")
        with closing(sqlite3.connect(cls.database)) as connection, connection:
            connection.execute("UPDATE users SET parol_hash = ?", (password_hash,))

    @classmethod
    def tearDownClass(cls):
        app.config.update(TESTING=False, DATABASE=cls.old_database)
        cls.directory.cleanup()

    def setUp(self):
        self.client = app.test_client()

    def token(self):
        with self.client.session_transaction() as session:
            return session["csrf_token"]

    def login(self, username, password="test-password"):
        self.client.get("/login")
        return self.client.post("/login", data={"username": username, "password": password,
                                                 "csrf_token": self.token()})

    def test_login_logout_and_plan(self):
        self.assertEqual(self.client.get("/plan").status_code, 302)
        self.assertEqual(self.client.post("/login", data={}).status_code, 400)
        self.assertEqual(self.login("operator_a", "wrong").status_code, 200)
        self.assertEqual(self.login("operator_a").status_code, 302)
        response = self.client.get("/plan")
        self.assertEqual(response.status_code, 200)
        response.close()
        self.assertEqual(self.client.post("/logout").status_code, 400)
        self.client.get("/")
        self.assertEqual(self.client.post("/logout", data={"csrf_token": self.token()}).status_code, 302)
        self.assertEqual(self.client.get("/plan").status_code, 302)

    def test_all_roles_follow_matrix_in_menu_and_decorator(self):
        with closing(sqlite3.connect(self.database)) as connection:
            accounts = connection.execute(
                "SELECT positions.platforma_rolu, MIN(users.login) FROM users "
                "JOIN positions ON users.vezife_kodu=positions.kod GROUP BY positions.platforma_rolu"
            ).fetchall()
        with (seed.DOCS / "09_selahiyyet.csv").open(encoding="utf-8-sig", newline="") as file:
            matrix = {row["rol"]: row for row in csv.DictReader(file)}
        self.assertEqual(set(matrix), {role for role, _ in accounts})
        for role, username in accounts:
            with self.subTest(role=role):
                self.client = app.test_client()
                self.assertEqual(self.login(username).status_code, 302)
                page = self.client.get("/").get_data(as_text=True)
                for module, label in MODULES.items():
                    allowed = matrix[role][module] != "-"
                    # Yan menyuda hər hazır modulun keçidi data-module ilə işarələnir; hazır olmayan modul göstərilmir.
                    self.assertIn(module, LIVE_MODULES, module)
                    rendered = f'data-module="{module}"' in page
                    self.assertEqual(rendered, allowed, (role, module))
                    if allowed:
                        self.assertIn(f'<span class="nav-text">{label}</span>', page, (role, module))
                    for action, levels in {"read": "OYT", "write": "YT", "approve": "T"}.items():
                        response = self.client.get(f"/_test_permission/{module}/{action}")
                        expected = 200 if matrix[role][module] in levels else 403
                        self.assertEqual(response.status_code, expected, (role, module, action))
                self.assertEqual('href="/idare-paneli/"' in page, role == "baş_muhendis")

    def test_password_command_hashes_password(self):
        result = app.test_cli_runner().invoke(args=["set-password", "operator_a"],
                                               input="new-password\nnew-password\n")
        self.assertEqual(result.exit_code, 0, result.output)
        with closing(sqlite3.connect(self.database)) as connection:
            password_hash = connection.execute("SELECT parol_hash FROM users WHERE login = 'operator_a'").fetchone()[0]
        self.assertTrue(check_password_hash(password_hash, "new-password"))
        self.assertNotEqual(password_hash, "new-password")
        self.assertEqual(self.login("operator_a", "new-password").status_code, 302)


if __name__ == "__main__":
    unittest.main()
