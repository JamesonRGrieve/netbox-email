# SPDX-License-Identifier: AGPL-3.0-or-later
"""Model tests against a real DB (no mocks): creation, str, choice-color, constraints, cascades."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import ProtectedError
from django.db.utils import IntegrityError
from django.test import TestCase
from tenancy.models import Tenant

from netbox_email.choices import MailboxTypeChoices, MailDomainTypeChoices, RelayAuthChoices
from netbox_email.models import MailAlias, Mailbox, MailDomain, MailRelay


def make_domain(name: str = "example.com", domain_type: str = MailDomainTypeChoices.LOCAL) -> MailDomain:
    return MailDomain.objects.create(name=name, domain_type=domain_type)


class MailDomainModelTest(TestCase):
    def test_create_str_url_and_type_color(self) -> None:
        d = make_domain()
        self.assertEqual(str(d), "example.com")
        self.assertIn("/plugins/email/domains/", d.get_absolute_url())
        self.assertEqual(d.get_domain_type_color(), "green")
        self.assertEqual(d.domain_type, MailDomainTypeChoices.LOCAL)

    def test_catchall_needs_a_full_address(self) -> None:
        d = make_domain("catch.example")
        d.is_catchall = True
        with self.assertRaises(ValidationError):
            d.full_clean()
        d.catchall_address = "jameson"
        with self.assertRaises(ValidationError):
            d.full_clean()
        d.catchall_address = "jameson@catch.example"
        d.full_clean()
        d.save()
        d.refresh_from_db()
        self.assertEqual(d.catchall_address, "jameson@catch.example")

    def test_tenant_link_protects_the_customer(self) -> None:
        customer = Tenant.objects.create(name="Customer B", slug="customer-b")
        d = MailDomain.objects.create(name="tenant.example", tenant=customer)
        self.assertEqual(list(MailDomain.objects.filter(tenant=customer)), [d])
        with self.assertRaises(ProtectedError), transaction.atomic():
            customer.delete()
        d.tenant = None
        d.full_clean()
        d.save()
        customer.delete()
        d.refresh_from_db()
        self.assertIsNone(d.tenant_id)

    def test_name_unique(self) -> None:
        make_domain("dup.example")
        with self.assertRaises(IntegrityError), transaction.atomic():
            MailDomain.objects.create(name="dup.example")

    def test_dkim_ref_is_a_path_not_a_key(self) -> None:
        d = MailDomain.objects.create(
            name="dkim.example", dkim_selector="default", dkim_key_ref="mail/dkim/dkim.example"
        )
        self.assertEqual(d.dkim_key_ref, "mail/dkim/dkim.example")
        self.assertEqual(d.dkim_selector, "default")


class MailboxModelTest(TestCase):
    domain: MailDomain

    @classmethod
    def setUpTestData(cls) -> None:
        cls.domain = make_domain("box.example")

    def test_str_url_defaults_and_type_color(self) -> None:
        m = Mailbox.objects.create(local_part="alice", domain=self.domain, credential_ref="mail/box/alice")
        self.assertEqual(str(m), "alice@box.example")
        self.assertIn("/plugins/email/mailboxes/", m.get_absolute_url())
        self.assertEqual(m.mailbox_type, MailboxTypeChoices.INDIVIDUAL)
        self.assertTrue(m.is_active)
        self.assertIsNone(m.quota_mb)
        self.assertEqual(m.credential_ref, "mail/box/alice")  # a path, not the secret
        self.assertEqual(m.get_mailbox_type_color(), "green")
        self.assertEqual(m.send_as_addresses, [])  # owned send-as addresses default to empty

    def test_send_as_addresses_roundtrip(self) -> None:
        m = Mailbox.objects.create(local_part="jameson", domain=self.domain)
        m.send_as_addresses = ["james@box.example", "jameson@zephyrex.dev"]
        m.save()
        m.refresh_from_db()
        self.assertEqual(m.send_as_addresses, ["james@box.example", "jameson@zephyrex.dev"])

    def test_shared_with_defaults_empty_and_roundtrips(self) -> None:
        Mailbox.objects.create(local_part="owner", domain=self.domain)
        m = Mailbox.objects.create(local_part="family", domain=self.domain, mailbox_type=MailboxTypeChoices.SHARED)
        self.assertEqual(m.shared_with, [])
        m.shared_with = ["owner@box.example"]
        m.full_clean()
        m.save()
        m.refresh_from_db()
        self.assertEqual(m.shared_with, ["owner@box.example"])
        self.assertEqual(m.address, "family@box.example")

    def test_shared_with_matches_addresses_case_insensitively(self) -> None:
        Mailbox.objects.create(local_part="dana", domain=self.domain)
        m = Mailbox(local_part="team", domain=self.domain, shared_with=[" Dana@Box.Example "])
        m.full_clean()

    def test_shared_with_rejects_unknown_mailbox(self) -> None:
        m = Mailbox(local_part="lonely", domain=self.domain, shared_with=["ghost@box.example"])
        with self.assertRaises(ValidationError) as ctx:
            m.full_clean()
        self.assertIn("ghost@box.example", str(ctx.exception))

    def test_shared_with_rejects_itself(self) -> None:
        m = Mailbox.objects.create(local_part="self", domain=self.domain)
        m.shared_with = ["self@box.example"]
        with self.assertRaises(ValidationError):
            m.full_clean()

    def test_unique_local_part_per_domain(self) -> None:
        Mailbox.objects.create(local_part="bob", domain=self.domain)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Mailbox.objects.create(local_part="bob", domain=self.domain)

    def test_same_local_part_different_domain_allowed(self) -> None:
        other = make_domain("box2.example")
        Mailbox.objects.create(local_part="carol", domain=self.domain)
        Mailbox.objects.create(local_part="carol", domain=other)
        self.assertEqual(Mailbox.objects.filter(local_part="carol").count(), 2)

    def test_cascade_on_domain_delete(self) -> None:
        d = make_domain("cascade.example")
        Mailbox.objects.create(local_part="x", domain=d)
        MailAlias.objects.create(source_local_part="y", domain=d, destinations=["x@cascade.example"])
        d.delete()
        self.assertEqual(Mailbox.objects.filter(local_part="x").count(), 0)
        self.assertEqual(MailAlias.objects.filter(source_local_part="y").count(), 0)


class MailAliasModelTest(TestCase):
    domain: MailDomain

    @classmethod
    def setUpTestData(cls) -> None:
        cls.domain = make_domain("alias.example")

    def test_str_url_and_destinations_array(self) -> None:
        a = MailAlias.objects.create(
            source_local_part="team",
            domain=self.domain,
            destinations=["alice@alias.example", "bob@remote.example"],
        )
        self.assertEqual(str(a), "team@alias.example")
        self.assertIn("/plugins/email/aliases/", a.get_absolute_url())
        self.assertEqual(a.destinations, ["alice@alias.example", "bob@remote.example"])
        self.assertTrue(a.is_active)

    def test_default_destinations_is_empty_list(self) -> None:
        a = MailAlias.objects.create(source_local_part="empty", domain=self.domain)
        self.assertEqual(a.destinations, [])

    def test_unique_source_per_domain(self) -> None:
        MailAlias.objects.create(source_local_part="sales", domain=self.domain, destinations=["a@x"])
        with self.assertRaises(IntegrityError), transaction.atomic():
            MailAlias.objects.create(source_local_part="sales", domain=self.domain, destinations=["b@x"])


class MailRelayModelTest(TestCase):
    def test_str_url_defaults_and_auth_color(self) -> None:
        r = MailRelay.objects.create(name="smarthost", upstream_host="smtp.provider.example")
        self.assertEqual(str(r), "smarthost")
        self.assertIn("/plugins/email/relays/", r.get_absolute_url())
        self.assertEqual(r.upstream_port, 587)
        self.assertEqual(r.auth_type, RelayAuthChoices.PLAIN)
        self.assertTrue(r.use_tls)
        self.assertEqual(r.get_auth_type_color(), "blue")

    def test_name_unique(self) -> None:
        MailRelay.objects.create(name="dup-relay", upstream_host="a.example")
        with self.assertRaises(IntegrityError), transaction.atomic():
            MailRelay.objects.create(name="dup-relay", upstream_host="b.example")

    def test_sender_domains_default_and_roundtrip(self) -> None:
        r = MailRelay.objects.create(name="smarthost-a", upstream_host="mail.smtp.example")
        self.assertEqual(r.sender_domains, [])
        r.sender_domains = ["a.example", "b.example"]
        r.full_clean()
        r.save()
        r.refresh_from_db()
        self.assertEqual(r.sender_domains, ["a.example", "b.example"])

    def test_sender_domain_claimed_by_one_relay_only(self) -> None:
        MailRelay.objects.create(name="smarthost-b", upstream_host="mail.smtp.example", sender_domains=["dup.example"])
        other = MailRelay(name="smarthost-c", upstream_host="mail.smtp.example", sender_domains=[" DUP.example "])
        with self.assertRaises(ValidationError) as ctx:
            other.full_clean()
        self.assertIn("smarthost-b", str(ctx.exception))

    def test_relay_may_keep_its_own_domains_on_edit(self) -> None:
        r = MailRelay.objects.create(
            name="smarthost-d", upstream_host="mail.smtp.example", sender_domains=["own.example"]
        )
        r.upstream_port = 2525
        r.full_clean()

    def test_credential_ref_is_a_path(self) -> None:
        r = MailRelay.objects.create(
            name="auth-relay",
            upstream_host="smtp.example",
            auth_type=RelayAuthChoices.CRAM_MD5,
            credential_ref="mail/relay/auth-relay",
        )
        self.assertEqual(r.credential_ref, "mail/relay/auth-relay")  # a path, not the secret
        self.assertEqual(r.get_auth_type_color(), "green")
