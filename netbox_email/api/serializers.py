# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import Any

from netbox.api.serializers import NetBoxModelSerializer
from netbox_services.api.serializers import ServiceInstanceSerializer
from rest_framework import serializers
from tenancy.api.serializers import TenantSerializer

from ..models import MailAlias, Mailbox, MailDomain, MailRelay


class MailDomainSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_email-api:maildomain-detail")
    service_instance: ServiceInstanceSerializer = ServiceInstanceSerializer(
        nested=True, required=False, allow_null=True
    )
    tenant: TenantSerializer = TenantSerializer(nested=True, required=False, allow_null=True)

    class Meta:
        model = MailDomain
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "name",
            "domain_type",
            "service_instance",
            "tenant",
            "is_catchall",
            "catchall_address",
            "dkim_selector",
            "dkim_key_ref",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "name", "domain_type")


class MailboxSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_email-api:mailbox-detail")
    domain: MailDomainSerializer = MailDomainSerializer(nested=True)

    class Meta:
        model = Mailbox
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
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
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "local_part", "domain")


class MailAliasSerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_email-api:mailalias-detail")
    domain: MailDomainSerializer = MailDomainSerializer(nested=True)

    class Meta:
        model = MailAlias
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "source_local_part",
            "domain",
            "destinations",
            "is_active",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "source_local_part", "domain")


class MailRelaySerializer(NetBoxModelSerializer):
    url: Any = serializers.HyperlinkedIdentityField(view_name="plugins-api:netbox_email-api:mailrelay-detail")
    service_instance: ServiceInstanceSerializer = ServiceInstanceSerializer(
        nested=True, required=False, allow_null=True
    )

    class Meta:
        model = MailRelay
        fields: tuple[str, ...] = (
            "id",
            "url",
            "display",
            "name",
            "upstream_host",
            "upstream_port",
            "auth_type",
            "credential_ref",
            "use_tls",
            "service_instance",
            "sender_domains",
            "tags",
            "custom_fields",
            "created",
            "last_updated",
        )
        brief_fields: tuple[str, ...] = ("id", "url", "display", "name", "upstream_host")
