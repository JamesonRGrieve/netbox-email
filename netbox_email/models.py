# SPDX-License-Identifier: AGPL-3.0-or-later
"""Native email-infrastructure source-of-truth models. ``MailDomain`` is the anchor: a domain the
mail server is authoritative for, optionally linked to the ``netbox_services.ServiceInstance`` that
serves it. Mailboxes and aliases hang off a domain; a ``MailRelay`` is a standalone
smarthost/forwarding proxy outbound mail is routed through.

FKs to sibling models use STRING labels ("netbox_services.ServiceInstance") — never import those
into this module.

SECRET POLICY: a mailbox password, a relay auth secret, and a DKIM private key are NEVER field
values here. ``Mailbox.credential_ref`` / ``MailRelay.credential_ref`` / ``MailDomain.dkim_key_ref``
are OpenBao PATH references (the netbox-services convention); the secret value stays in OpenBao.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from django.contrib.postgres.fields import ArrayField
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from netbox.models import NetBoxModel

from .choices import MailboxTypeChoices, MailDomainTypeChoices, RelayAuthChoices

if TYPE_CHECKING:
    from netbox_services.models import ServiceInstance
    from tenancy.models import Tenant

DEFAULT_SUBMISSION_PORT = 587


class MailDomain(NetBoxModel):
    """A mail domain the server is authoritative for. ``domain_type`` selects how the server treats
    it (hosts mailboxes / relays onward / whole-domain alias). ``is_catchall`` routes otherwise
    unmatched local parts to a catch-all. ``dkim_key_ref`` is an OpenBao PATH to the DKIM private
    key — never the key material."""

    name: models.CharField[str] = models.CharField(
        max_length=255, unique=True, help_text="The mail domain (e.g. example.com)."
    )
    domain_type: models.CharField[str] = models.CharField(
        max_length=16, choices=MailDomainTypeChoices, default=MailDomainTypeChoices.LOCAL
    )
    service_instance: models.ForeignKey[ServiceInstance | None] = models.ForeignKey(
        "netbox_services.ServiceInstance",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mail_domains",
        help_text="The netbox-services mail server (Stalwart, etc.) serving this domain.",
    )
    service_instance_id: int | None
    tenant: models.ForeignKey[Tenant | None] = models.ForeignKey(
        "tenancy.Tenant",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="mail_domains",
        verbose_name=_("tenant"),
        help_text=_("The customer this domain's mail is for, so its mailboxes can be counted per customer."),
    )
    tenant_id: int | None
    is_catchall: models.BooleanField[bool] = models.BooleanField(
        default=False, help_text="Route unmatched local parts to a catch-all mailbox."
    )
    catchall_address: models.CharField[str] = models.CharField(
        max_length=254,
        blank=True,
        help_text="The address that receives mail for unmatched local parts (required when is_catchall).",
    )
    dkim_selector: models.CharField[str] = models.CharField(
        max_length=63, blank=True, help_text="DKIM selector (the s= tag, e.g. 'default')."
    )
    dkim_key_ref: models.CharField[str] = models.CharField(
        max_length=255, blank=True, help_text="OpenBao path for the DKIM private key — NEVER the key."
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["name"]
        verbose_name = "Mail Domain"

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        super().clean()
        if self.is_catchall and not self.catchall_address:
            raise ValidationError(
                {"catchall_address": "A catch-all domain needs the address its unmatched mail goes to."}
            )
        if self.catchall_address and "@" not in self.catchall_address:
            raise ValidationError({"catchall_address": "Must be a full address (local@domain)."})

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_email:maildomain", args=[self.pk])

    def get_domain_type_color(self) -> str | None:
        return MailDomainTypeChoices.colors.get(self.domain_type)


class Mailbox(NetBoxModel):
    """A mailbox under a domain. ``local_part`` is the part before the ``@``; the full address is
    ``local_part@domain``. ``credential_ref`` is an OpenBao PATH — never the password. ``quota_mb``
    NULL = no quota (server default)."""

    local_part: models.CharField[str] = models.CharField(max_length=255, help_text="The part before the '@'.")
    if TYPE_CHECKING:
        domain_id: int

    domain: models.ForeignKey[MailDomain] = models.ForeignKey(
        MailDomain, on_delete=models.CASCADE, related_name="mailboxes"
    )
    mailbox_type: models.CharField[str] = models.CharField(
        max_length=16, choices=MailboxTypeChoices, default=MailboxTypeChoices.INDIVIDUAL
    )
    display_name: models.CharField[str] = models.CharField(max_length=255, blank=True)
    quota_mb: models.PositiveIntegerField[int | None] = models.PositiveIntegerField(
        null=True, blank=True, help_text="Quota in MiB (NULL = server default)."
    )
    credential_ref: models.CharField[str] = models.CharField(
        max_length=255, blank=True, help_text="OpenBao path for the password — NEVER the secret."
    )
    send_as_addresses: ArrayField[list[str]] = ArrayField(
        models.CharField(max_length=320),
        default=list,
        blank=True,
        help_text="Additional addresses this account OWNS as send-as identities — it may both receive at "
        "and send from each with the domain's DKIM authority (the mail server's account-alias set, e.g. "
        "Stalwart x:Account aliases). Full addresses, distinct from a forwarding MailAlias.",
    )
    shared_with: ArrayField[list[str]] = ArrayField(
        models.CharField(max_length=320),
        default=list,
        blank=True,
        help_text="Addresses of the mailboxes whose owners also open THIS mailbox in their mail client, "
        "authenticating with this mailbox's own credential — so each receives at and sends as this address "
        "(e.g. a second personal mailbox, or a shared mailbox for several people). Each entry must be another "
        "mailbox defined here.",
    )
    is_active: models.BooleanField[bool] = models.BooleanField(default=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["domain", "local_part"]
        verbose_name = "Mailbox"
        verbose_name_plural = "Mailboxes"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["local_part", "domain"], name="netbox_email_mailbox_unique_local_part_domain"
            ),
        )

    def __str__(self) -> str:
        return f"{self.local_part}@{self.domain}"

    @property
    def address(self) -> str:
        return f"{self.local_part}@{self.domain.name}".lower()

    def clean(self) -> None:
        super().clean()
        wanted = [a.strip().lower() for a in self.shared_with]
        if self.domain_id and self.address in wanted:
            raise ValidationError({"shared_with": "A mailbox cannot be shared with itself."})
        known = {m.address for m in Mailbox.objects.select_related("domain")}
        unknown = [a for a in wanted if a not in known]
        if unknown:
            raise ValidationError({"shared_with": f"Not a defined mailbox: {', '.join(unknown)}"})

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_email:mailbox", args=[self.pk])

    def get_mailbox_type_color(self) -> str | None:
        return MailboxTypeChoices.colors.get(self.mailbox_type)


class MailAlias(NetBoxModel):
    """A forwarding alias: mail to ``source_local_part@domain`` is fanned out to every address in
    ``destinations``. The destinations are arbitrary addresses (local or remote), stored as a Postgres
    array — the mail server's virtual-alias map."""

    source_local_part: models.CharField[str] = models.CharField(
        max_length=255, help_text="The alias local part (before the '@')."
    )
    domain: models.ForeignKey[MailDomain] = models.ForeignKey(
        MailDomain, on_delete=models.CASCADE, related_name="aliases"
    )
    domain_id: int
    destinations: ArrayField[list[str]] = ArrayField(
        models.CharField(max_length=320),
        default=list,
        help_text="Destination addresses mail is forwarded to.",
    )
    is_active: models.BooleanField[bool] = models.BooleanField(default=True)

    class Meta:
        ordering: ClassVar[list[str]] = ["domain", "source_local_part"]
        verbose_name = "Mail Alias"
        verbose_name_plural = "Mail Aliases"
        constraints: tuple[models.UniqueConstraint, ...] = (
            models.UniqueConstraint(
                fields=["source_local_part", "domain"],
                name="netbox_email_mailalias_unique_source_domain",
            ),
        )

    def __str__(self) -> str:
        return f"{self.source_local_part}@{self.domain}"

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_email:mailalias", args=[self.pk])


class MailRelay(NetBoxModel):
    """A forwarding relay / smarthost outbound mail is routed through. ``auth_type`` selects the
    SMTP AUTH mechanism; ``credential_ref`` is an OpenBao PATH to the relay credential (never the
    secret). Optionally linked to the ``netbox_services.ServiceInstance`` that runs the relay."""

    name: models.CharField[str] = models.CharField(max_length=100, unique=True)
    upstream_host: models.CharField[str] = models.CharField(max_length=255, help_text="Upstream smarthost hostname/IP.")
    upstream_port: models.PositiveIntegerField[int] = models.PositiveIntegerField(default=DEFAULT_SUBMISSION_PORT)
    auth_type: models.CharField[str] = models.CharField(
        max_length=16, choices=RelayAuthChoices, default=RelayAuthChoices.PLAIN
    )
    credential_ref: models.CharField[str] = models.CharField(
        max_length=255, blank=True, help_text="OpenBao path for the relay credential — NEVER the secret."
    )
    use_tls: models.BooleanField[bool] = models.BooleanField(default=True)
    service_instance: models.ForeignKey[ServiceInstance | None] = models.ForeignKey(
        "netbox_services.ServiceInstance",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mail_relays",
        help_text="The netbox-services instance running this relay (composition link).",
    )
    service_instance_id: int | None
    sender_domains: ArrayField[list[str]] = ArrayField(
        models.CharField(max_length=253),
        default=list,
        blank=True,
        help_text="Sender domains whose outbound mail to non-local recipients leaves through this relay (e.g. a "
        "smarthost account the domain is verified on). A domain may be claimed by at most one relay.",
    )

    class Meta:
        ordering: ClassVar[list[str]] = ["name"]
        verbose_name = "Mail Relay"

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        super().clean()
        wanted = {d.strip().lower() for d in self.sender_domains}
        claimed = {d.lower(): r.name for r in MailRelay.objects.exclude(pk=self.pk) for d in r.sender_domains}
        taken = sorted(f"{d} ({claimed[d]})" for d in wanted if d in claimed)
        if taken:
            raise ValidationError({"sender_domains": f"Already routed through another relay: {', '.join(taken)}"})

    def get_absolute_url(self) -> str:
        return reverse("plugins:netbox_email:mailrelay", args=[self.pk])

    def get_auth_type_color(self) -> str | None:
        return RelayAuthChoices.colors.get(self.auth_type)
