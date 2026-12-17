# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE
#
# Pure unit tests for ADR-0043: Frappe OS shows exactly Desk's apps. Desk's app list is injected,
# so these run with no site/DB:
#   ./env/bin/python -m unittest frappe.os_core.test_desk_apps

import unittest
from unittest import mock

from frappe.os_core import contributions, desk_apps

FRAPPE = {
	"app_name": "frappe",
	"app_title": "Frappe Framework",
	"app_route": "/app/build",
	"app_logo_url": "/f.svg",
}
GAMEPLAN = {"app_name": "gameplan", "app_title": "Gameplan", "app_route": "/g", "app_logo_url": "/g.png"}


class DeskAppsCase(unittest.TestCase):
	def setUp(self):
		patches = [
			mock.patch.object(desk_apps, "desk_apps", return_value=[FRAPPE, GAMEPLAN]),
			mock.patch.object(contributions.manifest, "app_declaration", return_value=None),
		]
		for patch in patches:
			patch.start()
			self.addCleanup(patch.stop)


class TestDeskAppList(DeskAppsCase):
	def test_app_names_are_desk_apps_in_desk_order(self):
		self.assertEqual(desk_apps.app_names(), ["frappe", "gameplan"])
		self.assertEqual(contributions._installed_os_apps(), ["frappe", "gameplan"])

	def test_desk_app_finds_one_or_none(self):
		self.assertEqual(desk_apps.desk_app("gameplan"), GAMEPLAN)
		self.assertIsNone(desk_apps.desk_app("erpnext"))

	def test_desk_routes(self):
		for route in ("/app/build", "/app", "/desk", "/desk/users", "", None):
			self.assertTrue(desk_apps.is_desk_route(route), route)
		for route in ("/g", "/raven", "/application", "/desktop"):
			self.assertFalse(desk_apps.is_desk_route(route), route)

	def test_logo_hook_list_becomes_one_url(self):
		self.assertEqual(
			desk_apps._with_single_logo({"app_logo_url": ["/a.svg", "/b.svg"]})["app_logo_url"], "/b.svg"
		)
		self.assertIsNone(desk_apps._with_single_logo({"app_logo_url": []})["app_logo_url"])
		self.assertEqual(desk_apps._with_single_logo({"app_logo_url": "/a.svg"})["app_logo_url"], "/a.svg")


class TestAppIdentityFromDesk(DeskAppsCase):
	def test_title_and_logo_come_from_desk(self):
		payload = contributions._app_contribution("gameplan", 1)["payload"]
		self.assertEqual(payload, {"id": "gameplan", "name": "Gameplan", "logo": "/g.png"})

	def test_manifest_title_and_logo_are_ignored(self):
		contributions.manifest.app_declaration.return_value = {
			"title": "Old",
			"logo": "/old.svg",
			"color": "teal",
		}
		payload = contributions._app_contribution("gameplan", 1)["payload"]
		self.assertEqual((payload["name"], payload["logo"], payload["color"]), ("Gameplan", "/g.png", "teal"))


class TestFramedDefaultSurface(DeskAppsCase):
	def test_own_frontend_lands_on_its_framed_applet(self):
		surface = contributions._default_surface_contribution("gameplan")
		self.assertEqual(surface["payload"], {"applet": "gameplan-web"})

	def test_desk_route_has_no_declared_default(self):
		self.assertIsNone(contributions._default_surface_contribution("frappe"))

	def test_manifest_default_surface_wins(self):
		contributions.manifest.app_declaration.return_value = {"default_surface": {"applet": "chat"}}
		self.assertEqual(
			contributions._default_surface_contribution("gameplan")["payload"], {"applet": "chat"}
		)

	def test_one_framed_applet_per_own_frontend_app(self):
		rows = contributions.framed_applet_contributions()
		self.assertEqual([row["name"] for row in rows], ["gameplan-web"])
		self.assertEqual(rows[0]["sourceApp"], "gameplan")
		self.assertEqual(
			rows[0]["payload"],
			{
				"appletId": "gameplan-web",
				"appId": "gameplan",
				"label": "Gameplan",
				"kind": "framed",
				"nav": False,
				"route": "/g",
			},
		)

	def test_no_framed_applet_when_manifest_declares_a_default(self):
		contributions.manifest.app_declaration.return_value = {"default_surface": {"applet": "chat"}}
		self.assertEqual(contributions.framed_applet_contributions(), [])


if __name__ == "__main__":
	unittest.main()
