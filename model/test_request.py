import unittest

from request_text import COLUMNS, from_csic, from_log, from_sr, group_key, scored_text


class RequestTests(unittest.TestCase):
    def test_only_what_a_stranger_writes(self):
        row = dict.fromkeys(COLUMNS.values(), "")
        row.update(request_http_method="GET", request_http_request="/A%2520B?x=4", request_host="ignored",
                   request_user_agent="Mozilla/5.0 (Windows)", request_cookie="a=1; b=%3Cb%3E", request_body="Hi",
                   response_http_status_code="403", src_ip="ignored", timestamp="ignored")
        self.assertEqual(from_sr(row), "/a b?x=4 hi b=<b>")

    def test_addresses_and_spaces(self):
        self.assertEqual(scored_text("https://example.org?a=2"), "/?a=2")
        self.assertEqual(scored_text("/a+%20%20b%C2%A0c"), "/a b c")
        self.assertEqual(scored_text("/a%0d%0ab"), "/a␤b")
        self.assertEqual(scored_text("/", [("Referer", "https://example.org/x")]), "/")
        self.assertEqual(scored_text("/", [("Referer", "https://example.org/x?q='")]), "/ /x?q='")
        self.assertEqual(scored_text("/", [("Authorization", "'"), ("If-None-Match", "'"), ("Sec-Ch-Ua", "'")]), "/")
        self.assertEqual(len(scored_text("/" + "a" * 5000)), 4000)

    def test_files(self):
        log = ['192.0.2.1 - - [1/Jan/2026:00:00:00 +0000] "GET /a?b=1 HTTP/1.1" 200 5 "-" "x \\"y\\" () { :;}"', "no request"]
        self.assertEqual(list(from_log(log)), ['/a?b=1 x "y" () { :;}'])
        doubled = r'192.0.2.1 - - [01/Jan/2026:00:00:00 +0000] "GET /a\\b HTTP/1.1" 200 5 "-" "x\\y"'
        self.assertEqual(list(from_log([doubled])), [r"/a\\b x\\y"])
        csic = "GET http://localhost:8080/a?b=1 HTTP/1.1\nHost: x\n\n\nPOST http://localhost:8080/c HTTP/1.1\nHost: x\n\nd=%27\n\n"
        self.assertEqual(list(from_csic(csic)), ["/a?b=1", "/c d='"])

    def test_groups_preserve_digit_count(self):
        self.assertEqual(group_key("a=123"), group_key("a=456"))
        self.assertNotEqual(group_key("a=1"), group_key("a=11"))
