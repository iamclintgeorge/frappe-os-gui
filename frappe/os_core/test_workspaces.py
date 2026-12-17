# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE
#
# Pure unit tests for ADR-0043 workspaces: each app's workspaces and their doctypes are read from
# Desk's app data and sidebars. Desk's data is injected, so no site/DB is needed:
#   bench run-tests --module frappe.os_core.test_workspaces

import unittest
from unittest import mock

from frappe.os_core import desk_apps, workspaces

FRAPPE = {"app_name": "frappe", "app_route": "/app/build", "workspaces": ["Automation", "Build", "Users"]}
GAMEPLAN = {"app_name": "gameplan", "app_route": "/g", "workspaces": []}
SIDEBARS = {
	"build": {
		"items": [
			{"type": "Link", "link_type": "DocType", "link_to": "DocType"},
			{"type": "Section Break", "link_type": "DocType", "link_to": None},
			{"type": "Link", "link_type": "Page", "link_to": "permission-manager"},
			{"type": "Link", "link_type": "DocType", "link_to": "Website Settings"},
			{"type": "Link", "link_type": "DocType", "link_to": "Report"},
			{"type": "Link", "link_type": "DocType", "link_to": "DocType"},
		]
	},
	"users": {"items": [{"type": "Link", "link_type": "DocType", "link_to": "User"}]},
}


class TestAppWorkspaces(unittest.TestCase):
	def test_one_workspace_per_desk_workspace_in_desk_order(self):
		out = workspaces.app_workspaces(FRAPPE, lambda name: [f"{name} Doc"])
		self.assertEqual([w["id"] for w in out], ["automation", "build", "users"])
		self.assertEqual([w["label"] for w in out], ["Automation", "Build", "Users"])
		self.assertEqual(out[1]["doctypes"], ["Build Doc"])

	def test_default_is_the_workspace_the_desk_route_opens(self):
		out = workspaces.app_workspaces(FRAPPE, lambda name: [])
		self.assertEqual([w["isDefault"] for w in out], [False, True, False])

	def test_each_workspace_carries_its_desk_cards(self):
		cards = {"Users": [{"name": "Users"}]}
		out = workspaces.app_workspaces(FRAPPE, lambda name: [], cards)
		self.assertEqual([w["cards"] for w in out], [[], [], [{"name": "Users"}]])

	def test_no_workspaces_yields_none(self):
		self.assertEqual(workspaces.app_workspaces(GAMEPLAN, lambda name: []), [])


class TestDefaultWorkspace(unittest.TestCase):
	def test_matches_the_routes_last_segment(self):
		self.assertEqual(workspaces.default_workspace(["Selling", "Stock"], "/desk/stock"), "Stock")
		self.assertEqual(
			workspaces.default_workspace(["Project Management"], "/app/project-management"),
			"Project Management",
		)

	def test_falls_back_to_the_first_workspace(self):
		self.assertEqual(workspaces.default_workspace(["Selling", "Stock"], "/g"), "Selling")
		self.assertEqual(workspaces.default_workspace(["Selling"], None), "Selling")

	def test_none_without_workspaces(self):
		self.assertIsNone(workspaces.default_workspace([], "/app/build"))


class TestSidebarDoctypes(unittest.TestCase):
	def test_keeps_openable_doctype_links_in_order_once(self):
		openable = {"DocType", "Report", "User"}
		self.assertEqual(workspaces.sidebar_doctypes(SIDEBARS["build"], openable), ["DocType", "Report"])

	def test_missing_sidebar_yields_nothing(self):
		self.assertEqual(workspaces.sidebar_doctypes(None, {"User"}), [])


class TestGetWorkspaces(unittest.TestCase):
	def test_reads_desk_apps_and_sidebars(self):
		with (
			mock.patch.object(desk_apps, "desk_apps", return_value=[FRAPPE, GAMEPLAN]),
			mock.patch.object(
				desk_apps, "workspace_sidebar", side_effect=lambda name: SIDEBARS.get(name.lower())
			),
			mock.patch.object(workspaces.frappe, "get_all", return_value=["DocType", "Report", "User"]),
			mock.patch.object(
				workspaces.number_cards, "workspace_cards", return_value={"Users": [{"name": "Users"}]}
			),
		):
			out = workspaces.get_workspaces()
		self.assertEqual(list(out), ["frappe"])
		by_id = {w["id"]: w for w in out["frappe"]}
		self.assertEqual(by_id["build"]["doctypes"], ["DocType", "Report"])
		self.assertEqual(by_id["users"]["doctypes"], ["User"])
		self.assertEqual(by_id["automation"]["doctypes"], [])
		self.assertEqual(by_id["users"]["cards"], [{"name": "Users"}])


if __name__ == "__main__":
	unittest.main()
