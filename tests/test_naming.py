import unittest

from website_manager.naming import (
    PALETTE,
    clean_service_name,
    clean_title,
    derive_monogram,
    is_human_title,
    pick_color,
    prettify_slug,
)


def _luminance(hex_color: str) -> float:
    value = hex_color.lstrip("#")
    channels = [int(value[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(one: str, two: str) -> float:
    hi, lo = sorted((_luminance(one), _luminance(two)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class NamingTests(unittest.TestCase):
    def test_clean_title(self):
        self.assertEqual(clean_title("ProyekKu — Manajemen Proyek"), "ProyekKu")
        self.assertEqual(clean_title("OpenCode Desktop · Setup"), "OpenCode Desktop")
        self.assertEqual(
            clean_title("Token Harbor - One API for the world's leading AI models"),
            "Token Harbor",
        )
        self.assertEqual(clean_title("  AGY   Quota Monitor "), "AGY Quota Monitor")
        self.assertEqual(clean_title(""), "")

    def test_is_human_title(self):
        self.assertTrue(is_human_title("ProyekKu"))
        self.assertTrue(is_human_title("AGY Quota Monitor"))
        self.assertFalse(is_human_title("Dashboard"))
        self.assertFalse(is_human_title("dashboard"))
        self.assertFalse(is_human_title("clip-studio local"))
        self.assertFalse(is_human_title("ab"))

    def test_clean_service_name(self):
        self.assertEqual(
            clean_service_name(
                "ProyekKu Next.js Project Management Server (port 3001)"
            ),
            "ProyekKu",
        )
        self.assertEqual(
            clean_service_name("Clip Studio frontend (Next.js, port 3200)"),
            "Clip Studio",
        )
        self.assertEqual(
            clean_service_name("Meja Cockpit - Pluang Dashboard (Next.js local)"),
            "Meja Cockpit",
        )
        self.assertEqual(
            clean_service_name("OpenCode Desktop setup dashboard (port 4780)"),
            "OpenCode Desktop",
        )
        self.assertEqual(
            clean_service_name("Antigravity Quota Monitor Web Dashboard (Tailscale)"),
            "Antigravity Quota Monitor",
        )
        self.assertEqual(
            clean_service_name("TokenHarbor proxy for Android Studio (port 8788)"),
            "TokenHarbor",
        )
        self.assertEqual(clean_service_name(""), "")

    def test_monogram(self):
        self.assertEqual(derive_monogram("Meja Cockpit"), "MC")
        self.assertEqual(derive_monogram("Nocturne"), "N")
        self.assertEqual(derive_monogram("AGY Quota Monitor"), "AQ")
        self.assertEqual(derive_monogram("   "), "?")
        self.assertEqual(derive_monogram("proyekku"), "P")

    def test_pick_color_deterministic(self):
        self.assertEqual(pick_color("auto-3001"), pick_color("auto-3001"))
        self.assertIn(pick_color("auto-3001"), PALETTE)
        keys = {pick_color(f"auto-{port}") for port in range(3000, 3020)}
        self.assertGreater(len(keys), 1)

    def test_prettify_slug(self):
        self.assertEqual(prettify_slug("situs-saya"), "Situs Saya")
        self.assertEqual(prettify_slug("web"), "Web")

    def test_palette_contrast_aa(self):
        for name, pair in PALETTE.items():
            ratio = _contrast(pair["bg"], pair["ink"])
            self.assertGreaterEqual(ratio, 4.5, f"kontras {name} hanya {ratio:.2f}")


if __name__ == "__main__":
    unittest.main()
