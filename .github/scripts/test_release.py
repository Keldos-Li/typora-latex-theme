import unittest

from release import SINGLE, SPLIT, ZIPS, notes, plan


def release(tag, beta=False, draft=False):
    return dict(tag_name=tag, draft=draft, prerelease=beta,
                html_url=f"https://example.org/{tag}",
                assets=[dict(name=name, state="uploaded",
                             browser_download_url=f"https://example.org/{tag}/{name}")
                        for name in ZIPS])


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        self.history = [release("v0.3.10"), release("v0.3.9"),
                        release("v0.3.12", draft=True), release("v0.3.13-rc", beta=True)]

    def test_patch_order_and_latest(self):
        self.assertEqual(plan(self.history, "typora-1"), dict(
            tag="v0.3.11", previous="v0.3.10", prerelease=False, latest=True))
        self.history.append(release("v1.0.0-beta.1", beta=True))
        self.assertTrue(plan(self.history, "typora-1")["latest"])
        self.history.append(release("v1.0.0"))
        self.assertFalse(plan(self.history, "typora-1")["latest"])

    def test_beta_then_stable(self):
        self.assertEqual(plan(self.history, "typora-2-beta")["tag"], "v1.0.0-beta.1")
        self.history.append(release("v1.2.0-beta.9", beta=True))
        self.assertEqual(plan(self.history, "typora-2-beta"), dict(
            tag="v1.2.0-beta.10", previous="v1.2.0-beta.9", prerelease=True, latest=False))
        stable = plan(self.history, "typora-2-stable")
        self.assertEqual(stable["tag"], "v1.2.0")
        self.assertTrue(stable["latest"])
        self.assertFalse(stable["prerelease"])
        self.history.append(release("v1.2.0"))
        self.assertEqual(plan(self.history, "typora-2-beta")["tag"], "v1.2.1-beta.1")
        self.assertEqual(plan(self.history, "typora-2-stable")["tag"], "v1.2.1")

    def test_manual_tag(self):
        self.assertEqual(plan(self.history, "typora-2-stable", "v1.3.0")["tag"], "v1.3.0")
        for channel, tag in [("typora-1", "v0.3.12"), ("typora-1", "v0.3.9"),
                             ("typora-1", "v1.0.0"), ("typora-2-stable", "v1.0.0-beta.1"),
                             ("typora-2-beta", "v1.0.0"), ("typora-2-stable", "v1.02.3"),
                             ("typora-2-stable", "v1.0.1\nlatest=true")]:
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                plan(self.history, channel, tag)

    def test_downloads(self):
        for packages in (SINGLE, SPLIT):
            body = notes("owner/repo", self.history, "v1.2.3-beta.1", packages)
            for name in packages:
                self.assertIn(f"releases/download/v1.2.3-beta.1/{name}", body)
            for name in ZIPS:
                self.assertIn(f"https://example.org/v0.3.10/{name}", body)
        body = notes("owner/repo", self.history + [release("v1.2.3")], "v0.3.11", ZIPS)
        self.assertIn("https://example.org/v1.2.3", body)

    def test_incomplete_downloads(self):
        self.history[0]["assets"][0]["state"] = "starter"
        with self.assertRaisesRegex(ValueError, "Missing downloads"):
            notes("owner/repo", self.history, "v1.0.0", SINGLE)
