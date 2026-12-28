import random
import unittest

import numpy as np

import attacks
from patterns import SIGNS, pattern_score
from review import DRAWN, count, draw, pending, plain, safe_cell, sample
from score import CALM, SIZE, STEP, VECTOR, Model, label, score99, windows, worst
from sites import part_of, website
from train import around

INDEX = {piece: int(VECTOR.transform([piece]).indices[0]) for piece in ("ab", "<s")}


def model(piece, weight, intercept=0.0):
    weights = np.zeros(2**19)
    weights[INDEX[piece]] = weight
    return Model(weights, intercept)


class ScoreTests(unittest.TestCase):
    def test_windows_cover_the_whole_text(self):
        self.assertEqual(windows("a" * SIZE), ["a" * SIZE])
        for length in (SIZE + 1, SIZE + STEP, 1000):
            text = "".join(chr(33 + i % 90) for i in range(length))
            cut = windows(text)
            self.assertTrue(all(len(part) == SIZE for part in cut))
            self.assertEqual((cut[0], cut[-1]), (text[:SIZE], text[-SIZE:]))
            self.assertTrue(all(any(text[i:i + 4] in part for part in cut) for i in range(length - 3)))

    def test_each_piece_counts_once(self):
        # "abab" holds ab, ba, aba, bab and abab.
        self.assertAlmostEqual(worst(["abab"], model("ab", 10))[0][0], 10 / np.sqrt(5 + CALM))

    def test_the_worst_window_decides(self):
        plain = "/shop/item/" * 40
        for at in (0, 200, len(plain)):
            margins, shown = worst([plain[:at] + "<s" + plain[at:], plain], model("<s", 9, -1))
            self.assertGreater(margins[0], 0)
            self.assertIn("<s", shown[0])
            self.assertEqual(margins[1], -1)

    def test_scale(self):
        cuts = [2, 1, 0]
        margins = np.linspace(-100, 100, 20001)
        scores = np.array([score99(x, cuts) for x in margins])
        self.assertTrue(np.all(np.diff(scores) <= 0))
        self.assertEqual((scores.min(), scores.max()), (1, 99))
        for line, edge, name in ((2, 20, "attack"), (1, 50, "likely attack"), (0, 80, "likely clean")):
            np.testing.assert_array_equal(scores <= edge, margins > line)
            self.assertEqual((label(edge), label(edge + 1) == name), (name, False))
        self.assertEqual(score99(1, [1, 1, 1]), 81)


class ExampleTests(unittest.TestCase):
    def test_a_website_is_in_one_part_only(self):
        self.assertEqual(website("www.shop.example.co.uk:443"), "example.co.uk")
        self.assertEqual(website("a.b.example.com"), "example.com")
        self.assertEqual(website("192.0.2.1"), "192.0.2.1")
        parts = [part_of(f"site{i}.example") for i in range(5000)]
        self.assertEqual([round(parts.count(p) / 5000, 1) for p in ("train", "validation", "test")], [0.6, 0.2, 0.2])

    def test_the_planted_string_is_in_the_request_and_in_its_window(self):
        rng = random.Random(1)
        for request in ("/", "/a/b?x=1&y=2", "/a?q=" + "z" * 900 + " name=anna"):
            for string in ("' or 1=1 --", "../" * 60):
                for _ in range(50):
                    text = attacks.plant(request, string, rng)
                    self.assertIn(string, text)
                    window = around(text, string, rng)
                    self.assertLessEqual(len(window), SIZE)
                    self.assertTrue(string[:4] in window or string[-4:] in window)

    def test_an_unread_header_value_is_left_out(self):
        rng = random.Random(1)
        for string, read in (("plain words", False), ("${jndi:ldap://a}", True)):
            texts = {attacks.plant("/a", string, rng) for _ in range(300)}
            self.assertEqual("/a" in texts, not read)
            self.assertTrue(all(string in attacks.put("/a", string, rng) for _ in range(300)))

    def test_ordinary_values_go_where_attack_strings_go(self):
        rows = [("a.example", "/find?q=red shoes&page=2 {\"q\":\"x=1\"}"), ("a.example", "/find?q=red shoes"),
                ("b.example", "/b?empty=&long=" + "z" * 401 + " name=anna"), ("b.example", "/b?t=1 name=anna&u=9")]
        values = attacks.ordinary_values(rows)
        self.assertEqual(values, [["2", "red shoes"], ["1", "9"]])
        rng = random.Random(1)
        texts = [attacks.ordinary("/a?x=1", values, rng) for _ in range(200)]
        self.assertTrue(all(value in text for text, value in texts))
        self.assertGreater(sum(" " in text.replace(value, "") for text, value in texts), 20)  # forms

    def test_other_spellings_stay_attacks(self):
        rng = random.Random(1)
        for string in ("../../etc/passwd", "1 union select 2", "${jndi:ldap://a}"):
            spelled = {attacks.respell(string, rng) for _ in range(200)}
            self.assertGreater(len(spelled), 4)
            self.assertEqual(attacks.respell("<b>", rng), "<b>")

    def test_patterns_are_distinct_hits(self):
        self.assertEqual(len(SIGNS), 25)
        self.assertEqual(pattern_score("/"), 0)
        self.assertEqual(pattern_score("<script <script"), 1)


class ReviewTests(unittest.TestCase):
    def test_missing_or_duplicate_rows_and_verdicts_are_reported_by_number(self):
        rows = [{"number": str(n), "request": f"/example/{n}", "verdict": ""} for n in range(1, 101)]
        self.assertTrue(pending(rows))
        for row in rows:
            row["verdict"] = "Harmless"
        self.assertFalse(pending(rows))
        with self.assertRaisesRegex(SystemExit, "Missing rows 100"):
            pending(rows[:-1])
        with self.assertRaisesRegex(SystemExit, "Duplicate rows 1"):
            pending(rows + [rows[0]])
        with self.assertRaisesRegex(SystemExit, "distinct"):
            pending([dict(rows[0], request=rows[1]["request"]), *rows[1:]])
        rows[2]["verdict"], rows[18]["verdict"] = None, "undecided"
        with self.assertRaisesRegex(SystemExit, "rows 3, 19"):
            pending(rows)

    def test_the_sample_follows_the_model(self):
        log = [f"/{i}" for i in range(400)]
        names = [("attack", "likely attack", "clean or likely clean", "clean or likely clean")[i % 4] for i in range(400)]
        chosen = sample(log, names)
        self.assertEqual(chosen, sample(log, names))
        self.assertTrue(all(name == names[int(text[1:])] for text, name in chosen))
        self.assertNotEqual(chosen, sample(log, names[1:] + names[:1]))

    def test_the_sheet_is_blind_and_counted_by_class(self):
        self.assertTrue(safe_cell("  =1").startswith("'"))
        for text in ("  =1", "/a", "'quoted", "'/x", "-1"):
            self.assertEqual(plain(safe_cell(text)), text)
        groups = {name: [f"{name} {i}" for i in range(200)] for name in DRAWN}
        chosen = draw(groups)
        self.assertEqual(chosen, draw(groups))
        self.assertEqual(len({text for text, _ in chosen}), sum(DRAWN.values()))
        classes = [name for _, name in chosen]
        self.assertNotEqual(classes, sorted(classes))
        rows = [{"verdict": " Attack" if name == "attack" else "harmless"} for name in classes]
        self.assertEqual([found for _, found in count(rows, classes).values()], [DRAWN["attack"], 0, 0])
        with self.assertRaises(SystemExit):
            count([{"verdict": ""}] * len(classes), classes)
