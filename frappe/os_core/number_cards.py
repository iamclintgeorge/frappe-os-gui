# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE
#
# Dashboard cards (ADR-0043): a workspace's cards are the Number Cards Desk shows on that workspace,
# permission-checked the way Desk checks them. Values are computed by Desk's own
# `number_card.get_result`, so a card reads the same number in the OS and in Desk.

import frappe
from frappe import _

CARD_FIELDS = [
	"name",
	"type",
	"document_type",
	"function",
	"aggregate_function_based_on",
	"parent_document_type",
	"filters_json",
	"dynamic_filters_json",
]


def workspace_cards(workspace_names):
	"""{workspace name: [card, ...]} in Desk's order, for the cards this user may see."""
	if not workspace_names or not frappe.has_permission("Number Card"):
		return {}
	rows = frappe.get_all(
		"Workspace Number Card",
		filters={"parenttype": "Workspace", "parent": ["in", workspace_names]},
		fields=["parent", "number_card_name", "label"],
		order_by="idx asc",
	)
	if not rows:
		return {}
	names = list({row.number_card_name for row in rows})
	cards = {
		card.name: card
		for card in frappe.get_all("Number Card", filters={"name": ["in", names]}, fields=CARD_FIELDS)
	}
	grouped = {}
	for row in rows:
		card = cards.get(row.number_card_name)
		if card and is_supported(card) and _may_see(card):
			grouped.setdefault(row.parent, []).append(card_payload(card, row.label))
	return grouped


def is_supported(card):
	"""Document Type cards with static filters. Report and Custom cards, and dynamic filters
	(JavaScript expressions Desk evaluates in the browser), are not supported yet."""
	return card.type == "Document Type" and not frappe.parse_json(card.dynamic_filters_json or "[]")


def card_payload(card, label):
	"""The client card: what Desk's `get_result` needs, plus the label Desk shows."""
	return {
		"name": card.name,
		"label": _(label or card.name),
		"doctype": card.document_type,
		"function": card.function,
		"aggregateField": card.aggregate_function_based_on,
		"parentDoctype": card.parent_document_type,
		"filters": frappe.parse_json(card.filters_json or "[]"),
	}


def _may_see(card):
	# Desk's own check, plus read access to the card's doctype so its value can be computed.
	return frappe.has_permission("Number Card", doc=card.name) and frappe.has_permission(
		card.document_type, "read"
	)
