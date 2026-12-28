import unittest

from request_text import from_sr, request_text, group_key, HEADERS


class RequestTests(unittest.TestCase):
    def test_only_request_fields(self):
        row = dict.fromkeys(HEADERS.values(), "")
        row.update(request_http_method="GET", request_http_request="/A%2520B?x=4",
                   request_host="ignored", request_accept="TEXT", request_body="Hi",
                   response_http_status_code="403", src_ip="ignored", timestamp="ignored")
        self.assertEqual(from_sr(row), "get /a b?x=4\naccept: text\n\nhi")

    def test_absolute_target_and_headers(self):
        self.assertEqual(request_text("GET", "https://example.org?a=2",
                                      {"host": "example.org", "dnt": "1.0"}, ""),
                         "get /?a=2\ndnt: 1")

    def test_groups_preserve_digit_count(self):
        self.assertEqual(group_key("a=123"), group_key("a=456"))
        self.assertNotEqual(group_key("a=1"), group_key("a=11"))

    def test_missing_method(self):
        with self.assertRaises(ValueError):
            request_text("", "/", {}, "")
