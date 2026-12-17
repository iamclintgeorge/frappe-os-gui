# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE
#
# Workspaces (ADR-0042, ADR-0043): each app's workspaces are exactly the ones Desk lists for it,
# each workspace's doctypes are the doctype links in Desk's own sidebar for it, already permission-
# filtered by Desk, and its dashboard cards are Desk's Number Cards for it. The OS keeps no workspace table. A workspace opens as its own window, identified
# by (app, workspace id); the id is the workspace name scrubbed, so URLs stay stable and readable.

import frappe
from frappe import _
from frappe.os_core import desk_apps, number_cards
from frappe.utils.caching import request_cache


@request_cache
def get_workspaces():
	"""The boot payload: {app: [workspace, ...]} for every Desk app that lists workspaces.
	Request-cached: the boot payload and the registry both read it."""
	apps = [app for app in desk_apps.desk_apps() if app.get("workspaces")]
	sidebar_doctypes = _openable_sidebar_doctypes()
	cards = number_cards.workspace_cards([name for app in apps for name in app["workspaces"]])
	return {app["app_name"]: app_workspaces(app, sidebar_doctypes, cards) for app in apps}


def app_workspaces(app, doctypes_for, cards=None):
	"""Pure: one Desk app entry → its workspaces in Desk's order. `doctypes_for(name)` gives a
	workspace's sidebar doctypes and `cards` maps a workspace name to its dashboard cards. The
	default is the workspace the app's Desk route opens."""
	cards = cards or {}
	names = app.get("workspaces") or []
	default = default_workspace(names, app.get("app_route"))
	return [
		{
			"id": frappe.scrub(name),
			"label": _(name),
			"isDefault": name == default,
			"doctypes": doctypes_for(name),
			"cards": cards.get(name, []),
		}
		for name in names
	]


def default_workspace(names, route):
	"""The workspace an app's Desk route lands on (`/app/build` → Build), else the first one."""
	last_segment = (route or "").rstrip("/").rsplit("/", 1)[-1]
	matches = [name for name in names if last_segment in (frappe.scrub(name), frappe.utils.slug(name))]
	return (matches or names or [None])[0]


def sidebar_doctypes(sidebar, openable):
	"""Pure: the doctype links of one Desk sidebar, in order, without repeats, keeping only the
	ones the OS can open as a list (`openable`)."""
	seen = []
	for item in (sidebar or {}).get("items", []):
		doctype = item.get("link_to")
		if item.get("type") != "Link" or item.get("link_type") != "DocType" or not doctype:
			continue
		if doctype in openable and doctype not in seen:
			seen.append(doctype)
	return seen


def _openable_sidebar_doctypes():
	"""Bind Desk's sidebars to the doctypes the OS can open as a list: not child tables, not
	singles (the OS has no single-doctype view yet)."""
	openable = set(frappe.get_all("DocType", filters={"istable": 0, "issingle": 0}, pluck="name"))
	return lambda name: sidebar_doctypes(desk_apps.workspace_sidebar(name), openable)
