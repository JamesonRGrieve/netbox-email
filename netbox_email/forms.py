# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from django import forms
from django.contrib.postgres.forms import SimpleArrayField
from django.utils.translation import gettext_lazy as _
from netbox.forms import NetBoxModelFilterSetForm, NetBoxModelForm
from tenancy.models import Tenant
from utilities.forms.fields import DynamicModelChoiceField, DynamicModelMultipleChoiceField, TagFilterField
from utilities.forms.rendering import FieldSet

from .choices import MailboxTypeChoices, MailDomainTypeChoices, RelayAuthChoices
from .models import MailAlias, Mailbox, MailDomain, MailRelay


class MailDomainForm(NetBoxModelForm):
    tenant: DynamicModelChoiceField = DynamicModelChoiceField(
        queryset=Tenant.objects.all(), required=False, label=_("Tenant")
    )
    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("name", "domain_type", "service_instance", "tenant", "is_catchall", "catchall_address", name="Domain"),
        FieldSet("dkim_selector", "dkim_key_ref", name="DKIM"),
    )

    class Meta:
        model = MailDomain
        fields: tuple[str, ...] = (
            "name",
            "domain_type",
            "service_instance",
            "tenant",
            "is_catchall",
            "catchall_address",
            "dkim_selector",
            "dkim_key_ref",
            "tags",
        )


class MailboxForm(NetBoxModelForm):
    domain: DynamicModelChoiceField = DynamicModelChoiceField(queryset=MailDomain.objects.all())
    send_as_addresses: SimpleArrayField = SimpleArrayField(
        forms.CharField(max_length=320),
        required=False,
        help_text="Comma-separated addresses this account owns as send-as identities.",
    )
    shared_with: SimpleArrayField = SimpleArrayField(
        forms.CharField(max_length=320),
        required=False,
        help_text="Comma-separated addresses of the mailboxes whose owners also open this mailbox.",
    )

    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("local_part", "domain", "mailbox_type", "display_name", name="Mailbox"),
        FieldSet("quota_mb", "credential_ref", "is_active", name="Quota / auth"),
        FieldSet("send_as_addresses", name="Send-as identities"),
        FieldSet("shared_with", name="Shared with"),
    )

    class Meta:
        model = Mailbox
        fields: tuple[str, ...] = (
            "local_part",
            "domain",
            "mailbox_type",
            "display_name",
            "quota_mb",
            "credential_ref",
            "send_as_addresses",
            "shared_with",
            "is_active",
            "tags",
        )


class MailAliasForm(NetBoxModelForm):
    domain: DynamicModelChoiceField = DynamicModelChoiceField(queryset=MailDomain.objects.all())
    destinations: SimpleArrayField = SimpleArrayField(
        forms.CharField(max_length=320),
        required=False,
        help_text="Comma-separated destination addresses.",
    )

    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("source_local_part", "domain", "destinations", "is_active", name="Alias"),
    )

    class Meta:
        model = MailAlias
        fields: tuple[str, ...] = ("source_local_part", "domain", "destinations", "is_active", "tags")


class MailRelayForm(NetBoxModelForm):
    sender_domains: SimpleArrayField = SimpleArrayField(
        forms.CharField(max_length=253),
        required=False,
        help_text="Comma-separated sender domains whose outbound mail leaves through this relay.",
    )

    fieldsets: tuple[FieldSet, ...] = (
        FieldSet("name", "upstream_host", "upstream_port", "use_tls", name="Relay"),
        FieldSet("auth_type", "credential_ref", "service_instance", name="Auth"),
        FieldSet("sender_domains", name="Routing"),
    )

    class Meta:
        model = MailRelay
        fields: tuple[str, ...] = (
            "name",
            "upstream_host",
            "upstream_port",
            "auth_type",
            "credential_ref",
            "use_tls",
            "service_instance",
            "sender_domains",
            "tags",
        )


class MailDomainFilterForm(NetBoxModelFilterSetForm):
    model = MailDomain
    domain_type: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=MailDomainTypeChoices, required=False)
    is_catchall: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tenant_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=Tenant.objects.all(), required=False, label=_("Tenant")
    )
    tag: TagFilterField = TagFilterField(MailDomain)


class MailboxFilterForm(NetBoxModelFilterSetForm):
    model = Mailbox
    domain_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=MailDomain.objects.all(), required=False, label="Domain"
    )
    mailbox_type: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=MailboxTypeChoices, required=False)
    is_active: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(Mailbox)


class MailAliasFilterForm(NetBoxModelFilterSetForm):
    model = MailAlias
    domain_id: DynamicModelMultipleChoiceField = DynamicModelMultipleChoiceField(
        queryset=MailDomain.objects.all(), required=False, label="Domain"
    )
    is_active: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(MailAlias)


class MailRelayFilterForm(NetBoxModelFilterSetForm):
    model = MailRelay
    auth_type: forms.MultipleChoiceField = forms.MultipleChoiceField(choices=RelayAuthChoices, required=False)
    use_tls: forms.NullBooleanField = forms.NullBooleanField(required=False)
    tag: TagFilterField = TagFilterField(MailRelay)
