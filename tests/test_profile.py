import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch
from scripts.update_profile import build_svg, event_label, public_repositories, text

NS = {"svg": "http://www.w3.org/2000/svg"}


class ProfileDashboardTests(unittest.TestCase):
    def test_push_without_count_does_not_invent_zero(self):
        event = {"type": "PushEvent", "repo": {"name": "owner/task-manager"}, "payload": {}}
        self.assertEqual(event_label(event), "Pushed to task-manager")
        event["payload"]["size"] = 4
        self.assertEqual(event_label(event), "Pushed 4 commit(s) to task-manager")

    def test_escaping_and_anchor(self):
        element = ET.fromstring(text(10, 20, "A & B < C", anchor="end"))
        self.assertEqual(element.text, "A & B < C")
        self.assertEqual(element.attrib["text-anchor"], "end")

    def test_donut_only_uses_repositories_with_languages(self):
        repos = [{"language": "Python"}, {"language": "Python"}, {"language": "JavaScript"}, {"language": None}]
        svg = build_svg({"public_repos": 4}, repos, [], "2026-12-26 00:00 UTC")
        root = ET.fromstring(svg)
        segments = [c for c in root.findall("svg:circle", NS) if "stroke-dasharray" in c.attrib]
        self.assertEqual(len(segments), 2)
        self.assertIn("2 · 67%", svg)
        self.assertIn("1 · 33%", svg)
        self.assertIn('text-anchor="end">github.com/', svg)

    def test_empty_profile(self):
        svg = build_svg({}, [], [], "2026-12-26 00:00 UTC")
        ET.fromstring(svg)
        self.assertIn("No public language data yet.", svg)
        self.assertIn("No recent public events found.", svg)

    @patch("scripts.update_profile.get_json")
    def test_public_repo_pagination(self, get_json):
        get_json.side_effect = [[{"name": f"repo{i}"} for i in range(100)], [{"name": "last"}]]
        self.assertEqual(len(public_repositories()), 101)
        self.assertIn("page=2", get_json.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
