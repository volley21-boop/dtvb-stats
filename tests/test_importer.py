import unittest
from importer import parse_ics, unescape_ical


SAMPLE = "\r\n".join([
    "BEGIN:VCALENDAR", "BEGIN:VEVENT", "UID:match-1",
    "DTSTART:20270109T180000Z", r"SUMMARY:DTVB vs Club\, adversaire",
    r"LOCATION:Gymnase\; Dijon", r"DESCRIPTION:Première ligne\nDeuxième ligne",
    "END:VEVENT", "BEGIN:VEVENT", "UID:match-1",
    "DTSTART:20270109T180000Z", "SUMMARY:Version mise à jour",
    "END:VEVENT", "END:VCALENDAR", "",
])


class ImporterTests(unittest.TestCase):
    def test_unescape(self):
        self.assertEqual(unescape_ical(r"A\, B\; C\\D\nE"), "A, B; C\\D\nE")

    def test_parse_and_deduplicate_by_uid(self):
        events = parse_ics(SAMPLE)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["uid"], "match-1")
        self.assertEqual(events[0]["title"], "Version mise à jour")
        self.assertIsNone(events[0]["home_score"])
        self.assertIsNone(events[0]["away_score"])


if __name__ == "__main__":
    unittest.main()
