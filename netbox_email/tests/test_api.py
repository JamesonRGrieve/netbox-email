# SPDX-License-Identifier: AGPL-3.0-or-later
"""REST API CRUD tests against a real DB + real API client (no mocks).

Composes the explicit CRUD mixins (no GraphQL type shipped yet). Mailbox / MailAlias rows target a
shared domain; unique constraints ((local_part, domain) / (source_local_part, domain)) keep the
create rows distinct.
"""

from __future__ import annotations

import unittest
from typing import TYPE_CHECKING, Any, ClassVar

from tenancy.models import Tenant
from utilities.testing import APIViewTestCases

from netbox_email.models import MailAlias, Mailbox, MailDomain, MailRelay

if TYPE_CHECKING:
    from django.db.models import Model


class _CRUD(
    APIViewTestCases.GetObjectViewTestCase,
    APIViewTestCases.ListObjectsViewTestCase,
    APIViewTestCases.CreateObjectViewTestCase,
    APIViewTestCases.UpdateObjectViewTestCase,
    APIViewTestCases.DeleteObjectViewTestCase,
):
    # Plugin API views register under the `plugins-api:<app_label>-api` namespace; without this
    # override the test base reverses `<app_label>-api:…` (no `plugins-api` prefix) and every test
    # fails with NoReverseMatch. See utilities/testing/api.py.
    view_namespace: ClassVar[str] = "plugins-api:netbox_email"

    @classmethod
    def setUpClass(cls) -> None:
        if cls is _CRUD:
            raise unittest.SkipTest("abstract API test base")
        super().setUpClass()


class MailDomainAPITest(_CRUD):
    create_data: ClassVar[list[dict[str, Any]]]

    model: type[Model] = MailDomain
    brief_fields: ClassVar[Any] = ["display", "domain_type", "id", "name", "url"]
    bulk_update_data: ClassVar[Any] = {"is_catchall": True, "catchall_address": "postmaster@example.net"}

    @classmethod
    def setUpTestData(cls) -> None:
        MailDomain.objects.bulk_create(
            [
                MailDomain(name="exist-a.example"),
                MailDomain(name="exist-b.example", domain_type="relay"),
                MailDomain(name="exist-c.example", domain_type="alias"),
            ]
        )
        customer = Tenant.objects.create(name="Customer C", slug="customer-c")
        cls.create_data = [
            {"name": "srv-a.example", "domain_type": "local", "tenant": customer.pk},
            {
                "name": "srv-b.example",
                "domain_type": "relay",
                "is_catchall": True,
                "catchall_address": "all@srv-b.example",
            },
            {"name": "srv-c.example", "domain_type": "alias", "dkim_selector": "s1", "dkim_key_ref": "mail/dkim/srv-c"},
        ]


class MailboxAPITest(_CRUD):
    create_data: ClassVar[list[dict[str, Any]]]

    model: type[Model] = Mailbox
    brief_fields: ClassVar[Any] = ["display", "domain", "id", "local_part", "url"]
    bulk_update_data: ClassVar[Any] = {"is_active": False}

    @classmethod
    def setUpTestData(cls) -> None:
        d = MailDomain.objects.create(name="box.example")
        Mailbox.objects.bulk_create(
            [
                Mailbox(local_part="a", domain=d),
                Mailbox(local_part="b", domain=d),
                Mailbox(local_part="c", domain=d),
            ]
        )
        cls.create_data = [
            {"local_part": "k1", "domain": d.pk, "mailbox_type": "individual", "credential_ref": "mail/box/k1"},
            {
                "local_part": "k2",
                "domain": d.pk,
                "mailbox_type": "shared",
                "quota_mb": 2048,
                "display_name": "Shared K2",
            },
            {"local_part": "k3", "domain": d.pk, "mailbox_type": "group"},
        ]


class MailAliasAPITest(_CRUD):
    create_data: ClassVar[list[dict[str, Any]]]

    model: type[Model] = MailAlias
    brief_fields: ClassVar[Any] = ["display", "domain", "id", "source_local_part", "url"]
    bulk_update_data: ClassVar[Any] = {"is_active": False}

    @classmethod
    def setUpTestData(cls) -> None:
        d = MailDomain.objects.create(name="alias.example")
        MailAlias.objects.bulk_create(
            [
                MailAlias(source_local_part="a", domain=d, destinations=["x@alias.example"]),
                MailAlias(source_local_part="b", domain=d, destinations=["y@alias.example"]),
                MailAlias(source_local_part="c", domain=d, destinations=["z@alias.example"]),
            ]
        )
        cls.create_data = [
            {"source_local_part": "k1", "domain": d.pk, "destinations": ["one@alias.example"]},
            {"source_local_part": "k2", "domain": d.pk, "destinations": ["a@r.example", "b@r.example"]},
            {"source_local_part": "k3", "domain": d.pk, "destinations": ["c@alias.example"]},
        ]


class MailRelayAPITest(_CRUD):
    create_data: ClassVar[list[dict[str, Any]]]

    model: type[Model] = MailRelay
    brief_fields: ClassVar[Any] = ["display", "id", "name", "upstream_host", "url"]
    bulk_update_data: ClassVar[Any] = {"use_tls": False}

    @classmethod
    def setUpTestData(cls) -> None:
        MailRelay.objects.bulk_create(
            [
                MailRelay(name="rel-a", upstream_host="a.example"),
                MailRelay(name="rel-b", upstream_host="b.example", auth_type="login"),
                MailRelay(name="rel-c", upstream_host="c.example", auth_type="login"),
            ]
        )
        cls.create_data = [
            {"name": "k1", "upstream_host": "smtp1.example", "upstream_port": 587, "auth_type": "plain"},
            {
                "name": "k2",
                "upstream_host": "smtp2.example",
                "auth_type": "cram_md5",
                "credential_ref": "mail/relay/k2",
            },
            {"name": "k3", "upstream_host": "smtp3.example", "auth_type": "none", "use_tls": False},
        ]
