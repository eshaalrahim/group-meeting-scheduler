"""Tests for server.py. Run with: python3 -m unittest -v"""
import io
import json
import os
import tempfile
import unittest
from wsgiref.util import setup_testing_defaults

import server

GOOD = {"name": "Project sync", "start": "2026-12-07", "end": "2026-12-11",
        "startHour": 9, "endHour": 21, "members": ["Ana", "Sam", "Priya"]}
BOXES = 5 * 12


def call(app, method, path, body=None, headers=None, raw=None):
    """Send one request to the WSGI app; return (status code, parsed body)."""
    data = raw if raw is not None else (
        json.dumps(body).encode() if body is not None else b"")
    path, _, query = path.partition("?")
    env = {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query,
           "CONTENT_LENGTH": str(len(data)), "CONTENT_TYPE": "application/json",
           "wsgi.input": io.BytesIO(data)}
    for k, v in (headers or {}).items():
        if k.lower() == "content-length":
            env["CONTENT_LENGTH"] = v
        else:
            env["HTTP_" + k.upper().replace("-", "_")] = v
    setup_testing_defaults(env)
    got = {}

    def start_response(status, hdrs):
        got["status"] = int(status.split()[0])
        got["headers"] = dict(hdrs)

    out = b"".join(app(env, start_response))
    if got["headers"].get("Content-Type", "").startswith("application/json"):
        return got["status"], json.loads(out)
    return got["status"], out


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.app = server.make_app(os.path.join(self.dir.name, "test.db"))

    def tearDown(self):
        self.dir.cleanup()

    def create(self, **changes):
        status, body = call(self.app, "POST", "/api/meetings", {**GOOD, **changes})
        self.assertEqual(status, 201, body)
        return body

    def member_id(self, meeting, name):
        return next(m["id"] for m in meeting["members"] if m["name"] == name)

    # --- create ---
    def test_create_returns_id_admin_key_and_meeting(self):
        body = self.create()
        self.assertGreaterEqual(len(body["id"]), 10)
        self.assertGreaterEqual(len(body["adminKey"]), 20)
        m = body["meeting"]
        self.assertEqual(m["days"], 5)
        self.assertEqual([x["name"] for x in m["members"]], ["Ana", "Sam", "Priya"])
        self.assertNotIn("adminKey", m)

    def test_create_rejects_each_bad_field(self):
        bad = {"name": "", "start": "2026-12-07", "end": "2026-12-30",
               "startHour": 21, "endHour": 9, "members": ["Ana", "ana"]}
        status, body = call(self.app, "POST", "/api/meetings", bad)
        self.assertEqual(status, 400)
        self.assertEqual(sorted(body["errors"]), ["dates", "hours", "members", "name"])

    def test_create_rejects_wrong_types(self):
        status, body = call(self.app, "POST", "/api/meetings",
                            {**GOOD, "members": "Ana", "startHour": "nine"})
        self.assertEqual(status, 400)
        self.assertIn("members", body["errors"])
        self.assertIn("hours", body["errors"])

    def test_bad_json_is_400(self):
        status, body = call(self.app, "POST", "/api/meetings", raw=b"{nope")
        self.assertEqual(status, 400)
        self.assertIn("error", body)

    def test_oversized_body_is_413(self):
        status, _ = call(self.app, "POST", "/api/meetings", raw=b"x" * 70000)
        self.assertEqual(status, 413)

    # --- get ---
    def test_get_meeting_with_no_replies(self):
        mid = self.create()["id"]
        status, body = call(self.app, "GET", f"/api/meetings/{mid}")
        self.assertEqual(status, 200)
        self.assertEqual(body["meeting"]["name"], "Project sync")
        self.assertEqual(body["replies"], {})

    def test_get_says_whether_the_organizer_key_is_right(self):
        made = self.create()
        url = f"/api/meetings/{made['id']}"
        _, plain = call(self.app, "GET", url)
        _, wrong = call(self.app, "GET", url, headers={"X-Admin-Key": "wrong"})
        _, right = call(self.app, "GET", url, headers={"X-Admin-Key": made["adminKey"]})
        self.assertEqual([plain["isAdmin"], wrong["isAdmin"], right["isAdmin"]],
                         [False, False, True])

    def test_non_ascii_organizer_key_is_just_wrong(self):
        made = self.create()
        url = f"/api/meetings/{made['id']}"
        status, body = call(self.app, "GET", url, headers={"X-Admin-Key": "é"})
        self.assertEqual((status, body["isAdmin"]), (200, False))
        status, _ = call(self.app, "PATCH", url, {"name": "x"}, {"X-Admin-Key": "é"})
        self.assertEqual(status, 403)

    def test_negative_content_length_is_refused(self):
        env_body = b'{"name": "x"}'
        status, body = call(self.app, "POST", "/api/meetings", raw=env_body,
                            headers={"Content-Length": "-1"})
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "The server couldn't read that request.")

    def test_unknown_meeting_is_404(self):
        status, body = call(self.app, "GET", "/api/meetings/doesnotexist")
        self.assertEqual(status, 404)
        self.assertIn("error", body)

    # --- replies ---
    def test_save_and_read_reply(self):
        made = self.create()
        ana = self.member_id(made["meeting"], "Ana")
        bits = "1" * 12 + "0" * 48
        status, _ = call(self.app, "PUT", f"/api/meetings/{made['id']}/replies/{ana}",
                         {"bits": bits})
        self.assertEqual(status, 200)
        _, body = call(self.app, "GET", f"/api/meetings/{made['id']}")
        self.assertEqual(body["replies"], {ana: bits})

    def test_two_people_saving_do_not_overwrite_each_other(self):
        made = self.create()
        ana = self.member_id(made["meeting"], "Ana")
        sam = self.member_id(made["meeting"], "Sam")
        url = f"/api/meetings/{made['id']}/replies/"
        call(self.app, "PUT", url + ana, {"bits": "1" * BOXES})
        call(self.app, "PUT", url + sam, {"bits": "0" * BOXES})
        call(self.app, "PUT", url + ana, {"bits": "01" * (BOXES // 2)})
        _, body = call(self.app, "GET", f"/api/meetings/{made['id']}")
        self.assertEqual(body["replies"], {ana: "01" * (BOXES // 2), sam: "0" * BOXES})

    def test_reply_with_wrong_length_is_400(self):
        made = self.create()
        ana = self.member_id(made["meeting"], "Ana")
        status, _ = call(self.app, "PUT", f"/api/meetings/{made['id']}/replies/{ana}",
                         {"bits": "101"})
        self.assertEqual(status, 400)

    def test_reply_with_bad_characters_is_400(self):
        made = self.create()
        ana = self.member_id(made["meeting"], "Ana")
        status, _ = call(self.app, "PUT", f"/api/meetings/{made['id']}/replies/{ana}",
                         {"bits": "2" * BOXES})
        self.assertEqual(status, 400)

    def test_reply_for_unknown_member_is_404(self):
        mid = self.create()["id"]
        status, body = call(self.app, "PUT", f"/api/meetings/{mid}/replies/zzz",
                            {"bits": "1" * BOXES})
        self.assertEqual(status, 404)
        self.assertIn("error", body)

    # --- organizer changes ---
    def test_rename_with_admin_key(self):
        made = self.create()
        status, body = call(self.app, "PATCH", f"/api/meetings/{made['id']}",
                            {"name": "Final sync"}, {"X-Admin-Key": made["adminKey"]})
        self.assertEqual(status, 200)
        self.assertEqual(body["meeting"]["name"], "Final sync")

    def test_wrong_or_missing_admin_key_is_403(self):
        mid = self.create()["id"]
        for headers in ({"X-Admin-Key": "wrong"}, {}):
            status, _ = call(self.app, "PATCH", f"/api/meetings/{mid}",
                             {"name": "Hacked"}, headers)
            self.assertEqual(status, 403)
        _, body = call(self.app, "GET", f"/api/meetings/{mid}")
        self.assertEqual(body["meeting"]["name"], "Project sync")

    def test_add_member(self):
        made = self.create()
        status, body = call(self.app, "PATCH", f"/api/meetings/{made['id']}",
                            {"addMember": "Jo"}, {"X-Admin-Key": made["adminKey"]})
        self.assertEqual(status, 200)
        self.assertEqual([m["name"] for m in body["meeting"]["members"]][-1], "Jo")

    def test_add_duplicate_member_is_400(self):
        made = self.create()
        status, body = call(self.app, "PATCH", f"/api/meetings/{made['id']}",
                            {"addMember": "SAM"}, {"X-Admin-Key": made["adminKey"]})
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "Sam is already in this meeting.")

    def test_remove_member_keeps_everyone_elses_hours(self):
        made = self.create()
        m = made["meeting"]
        ana, sam, priya = (self.member_id(m, n) for n in ("Ana", "Sam", "Priya"))
        url = f"/api/meetings/{made['id']}/replies/"
        call(self.app, "PUT", url + ana, {"bits": "1" * BOXES})
        call(self.app, "PUT", url + priya, {"bits": "0" * BOXES})
        status, body = call(self.app, "PATCH", f"/api/meetings/{made['id']}",
                            {"removeMember": ana}, {"X-Admin-Key": made["adminKey"]})
        self.assertEqual(status, 200)
        self.assertEqual([x["name"] for x in body["meeting"]["members"]], ["Sam", "Priya"])
        _, got = call(self.app, "GET", f"/api/meetings/{made['id']}")
        self.assertEqual(got["replies"], {priya: "0" * BOXES})
        # A stale page saving for the removed person gets a clear error.
        status, err = call(self.app, "PUT", url + ana, {"bits": "1" * BOXES})
        self.assertEqual(status, 404)
        self.assertIn("error", err)
        self.assertIn(sam, [x["id"] for x in got["meeting"]["members"]])

    def test_odd_remove_values_are_refused_not_crashing(self):
        made = self.create()
        for value in ([], {}, 7, None):
            status, body = call(self.app, "PATCH", f"/api/meetings/{made['id']}",
                                {"removeMember": value}, {"X-Admin-Key": made["adminKey"]})
            self.assertEqual(status, 404, value)
            self.assertIn("error", body)

    def test_cannot_remove_below_two_members(self):
        made = self.create(members=["Ana", "Sam"])
        sam = self.member_id(made["meeting"], "Sam")
        status, _ = call(self.app, "PATCH", f"/api/meetings/{made['id']}",
                         {"removeMember": sam}, {"X-Admin-Key": made["adminKey"]})
        self.assertEqual(status, 400)

    # --- pages and housekeeping ---
    def test_root_serves_the_page(self):
        status, body = call(self.app, "GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"Group Meeting Scheduler", body)

    def test_unknown_path_is_404(self):
        status, _ = call(self.app, "GET", "/../server.py")
        self.assertEqual(status, 404)

    def test_old_meetings_are_cleaned_up(self):
        old = self.create(start="2020-01-01", end="2020-01-02")["id"]
        self.create()   # creating any meeting runs the cleanup
        status, _ = call(self.app, "GET", f"/api/meetings/{old}")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
