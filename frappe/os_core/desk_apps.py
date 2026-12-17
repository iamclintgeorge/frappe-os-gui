# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE
#
# Desk is the single source of truth for which apps exist (ADR-0043). Frappe OS shows exactly the
# apps Desk's own app switcher shows, with Desk's title, logo, route and permission check, by
# calling Desk's boot code (`frappe.boot.load_desktop_data`). The OS keeps no app list of its own.

import re

import frappe
from frappe.utils.caching import request_cache

# Desk serves its own pages under /app and /desk. Any other route is the app's own frontend
# (Gameplan's /g, Raven's /raven), which the OS shows inside a framed window.
DESK_ROUTE = re.compile(r"^/(app|desk)(/|$)")


@request_cache
def desk_boot():
	"""Desk's own desktop boot data for this user (`app_data`, `workspace_sidebar_item`), built
	once per request by the same code Desk runs on every load."""
	from frappe.boot import load_desktop_data
	from frappe.desk.desktop import get_workspaces

	bootinfo = frappe._dict(workspaces=get_workspaces())
	load_desktop_data(bootinfo)
	return bootinfo


def desk_apps():
	"""The apps Desk's app switcher shows this user, in Desk's order (installed order, frappe
	first). Each is Desk's own `app_data` entry, with the logo hook value flattened to one URL."""
	return [_with_single_logo(app) for app in desk_boot().app_data if app.get("on_apps_screen")]


def workspace_sidebar(name):
	"""Desk's permission-filtered sidebar for one workspace, or None if Desk shows none."""
	return desk_boot().workspace_sidebar_item.get(name.lower())


def app_names():
	"""The names of the apps Frappe OS shows: Desk's, nothing added or removed."""
	return [app["app_name"] for app in desk_apps()]


def desk_app(name):
	"""Desk's entry for one app, or None if Desk does not show it to this user."""
	return next((app for app in desk_apps() if app["app_name"] == name), None)


def is_desk_route(route):
	"""True when the route opens a Desk page, so the OS can render the app natively."""
	return not route or bool(DESK_ROUTE.match(route))


def framed_applet_id(name):
	"""The id of the generated framed applet that shows an app's own frontend."""
	return f"{name}-web"


def _with_single_logo(app):
	# Desk falls back to the `app_logo_url` hook, which frappe.get_hooks returns as a list.
	logo = app.get("app_logo_url")
	if isinstance(logo, list):
		logo = logo[-1] if logo else None
	return {**app, "app_logo_url": logo}
