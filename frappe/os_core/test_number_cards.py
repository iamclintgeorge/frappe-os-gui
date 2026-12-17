# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE
#
# Pure unit tests for ADR-0043 dashboard cards: a workspace's cards are Desk's Number Cards, in
# Desk's order, permission-checked like Desk. The DB and permission seams are mocked:
#   bench run-tests --module frappe.os_core.test_number_cards

import unittest
from unittest import mock

import frappe
from frappe.os_core import number_cards


def card(name, **fields):
	defaults = {
		"name": name,
		"type": "Document Type",
		"document_type": "User",
		"function": "Count",
		"aggregate_function_based_on": None,
		"parent_document_type": None,
		"filters_json": "[]",
		"dynamic_filters_json": None,
	}
	return frappe._dict({**defaults, **fields})


ROWS = [
	frappe._dict(parent="Users", number_card_name="Users", label="System Users"),
	frappe._dict(parent="Users", number_card_name="Failed Logins", label=None),
	frappe._dict(parent="Website", number_card_name="Pages", label="Published Pages"),
]
CARDS = [
	card("Users", filters_json='[["User","user_type","=","System User"]]'),
	card("Failed Logins", document_type="Activity Log"),
	card(
		"Pages",
		document_type="Web Page",
		dynamic_filters_json='[["Web Page","modified",">","frappe.datetime.get_today()"]]',
	),
]


class TestWorkspaceCards(unittest.TestCase):
	def setUp(self):
		self.get_all = mock.patch.object(number_cards.frappe, "get_all", side_effect=[ROWS, CARDS]).start()
		self.has_permission = mock.patch.object(
			number_cards.frappe, "has_permission", return_value=True
		).start()
		self.addCleanup(mock.patch.stopall)

	def test_groups_supported_cards_per_workspace_in_order(self):
		out = number_cards.workspace_cards(["Users", "Website"])
		self.assertEqual([c["name"] for c in out["Users"]], ["Users", "Failed Logins"])
		self.assertNotIn("Website", out)  # its only card has dynamic filters

	def test_label_is_the_workspace_rows_label_else_the_card_name(self):
		out = number_cards.workspace_cards(["Users"])
		self.assertEqual([c["label"] for c in out["Users"]], ["System Users", "Failed Logins"])

	def test_payload_carries_what_desk_get_result_needs(self):
		users = number_cards.workspace_cards(["Users"])["Users"][0]
		self.assertEqual(users["doctype"], "User")
		self.assertEqual(users["function"], "Count")
		self.assertEqual(users["filters"], [["User", "user_type", "=", "System User"]])

	def test_skips_cards_the_user_may_not_see(self):
		self.has_permission.side_effect = lambda doctype, *args, **kwargs: doctype != "Activity Log"
		out = number_cards.workspace_cards(["Users"])
		self.assertEqual([c["name"] for c in out["Users"]], ["Users"])

	def test_nothing_without_number_card_permission(self):
		self.has_permission.return_value = False
		self.assertEqual(number_cards.workspace_cards(["Users"]), {})
		self.get_all.assert_not_called()

	def test_nothing_without_workspaces(self):
		self.assertEqual(number_cards.workspace_cards([]), {})
		self.get_all.assert_not_called()


class TestIsSupported(unittest.TestCase):
	def test_document_type_with_static_filters(self):
		self.assertTrue(number_cards.is_supported(card("A")))
		self.assertTrue(number_cards.is_supported(card("A", dynamic_filters_json="[]")))

	def test_report_custom_and_dynamic_filter_cards_are_not(self):
		self.assertFalse(number_cards.is_supported(card("A", type="Report")))
		self.assertFalse(number_cards.is_supported(card("A", type="Custom")))
		self.assertFalse(
			number_cards.is_supported(card("A", dynamic_filters_json='[["User","creation",">","x"]]'))
		)


if __name__ == "__main__":
	unittest.main()
