# SPDX-License-Identifier: AGPL-3.0-or-later
"""Global search: NetBox's search box finds these records by name first, then by their other text."""

from __future__ import annotations

from netbox.search import SearchIndex

from .models import MailAlias, Mailbox, MailDomain, MailRelay


class MailAliasIndex(SearchIndex):
    model = MailAlias
    fields: tuple[tuple[str, int], ...] = (("source_local_part", 100),)
    display_attrs: tuple[str, ...] = ()


class MailDomainIndex(SearchIndex):
    model = MailDomain
    fields: tuple[tuple[str, int], ...] = (("name", 100), ("catchall_address", 300))
    display_attrs: tuple[str, ...] = ()


class MailRelayIndex(SearchIndex):
    model = MailRelay
    fields: tuple[tuple[str, int], ...] = (("name", 100), ("upstream_host", 150))
    display_attrs: tuple[str, ...] = ()


class MailboxIndex(SearchIndex):
    model = Mailbox
    fields: tuple[tuple[str, int], ...] = (("local_part", 100), ("display_name", 150))
    display_attrs: tuple[str, ...] = ()


indexes: tuple[type[SearchIndex], ...] = (
    MailAliasIndex,
    MailDomainIndex,
    MailRelayIndex,
    MailboxIndex,
)
