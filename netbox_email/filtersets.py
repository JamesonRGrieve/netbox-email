# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING

import django_filters
from django.db.models import Q
from netbox.filtersets import NetBoxModelFilterSet
from tenancy.models import Tenant

from .choices import MailboxTypeChoices, MailDomainTypeChoices, RelayAuthChoices
from .models import MailAlias, Mailbox, MailDomain, MailRelay

if TYPE_CHECKING:
    from django.db.models import QuerySet

# Explicit FK filters: django-filter does NOT derive `<fk>_id` from a bare FK in Meta.fields, so
# `?domain_id=` would be silently ignored. NetBox convention is `<fk>_id` (by PK) + `<fk>` (name).


class _DomainFilterMixin(NetBoxModelFilterSet):
    domain_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="domain", queryset=MailDomain.objects.all(), label="Domain (ID)"
    )
    domain: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="domain__name",
        to_field_name="name",
        queryset=MailDomain.objects.all(),
        label="Domain (name)",
    )


class MailDomainFilterSet(NetBoxModelFilterSet):
    domain_type: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=MailDomainTypeChoices
    )
    tenant_id: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="tenant", queryset=Tenant.objects.all(), label="Tenant (ID)"
    )
    tenant: django_filters.ModelMultipleChoiceFilter = django_filters.ModelMultipleChoiceFilter(
        field_name="tenant__slug", to_field_name="slug", queryset=Tenant.objects.all(), label="Tenant (slug)"
    )

    class Meta:
        model = MailDomain
        fields: tuple[str, ...] = (
            "id",
            "name",
            "is_catchall",
            "catchall_address",
            "dkim_selector",
            "service_instance_id",
        )

    def search(self, queryset: QuerySet[MailDomain], name: str, value: str) -> QuerySet[MailDomain]:
        return queryset.filter(Q(name__icontains=value) | Q(dkim_selector__icontains=value))


class MailboxFilterSet(_DomainFilterMixin):
    mailbox_type: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=MailboxTypeChoices)

    class Meta:
        model = Mailbox
        fields: tuple[str, ...] = ("id", "local_part", "display_name", "quota_mb", "credential_ref", "is_active")

    def search(self, queryset: QuerySet[Mailbox], name: str, value: str) -> QuerySet[Mailbox]:
        return queryset.filter(
            Q(local_part__icontains=value) | Q(display_name__icontains=value) | Q(domain__name__icontains=value)
        )


class MailAliasFilterSet(_DomainFilterMixin):
    class Meta:
        model = MailAlias
        fields: tuple[str, ...] = ("id", "source_local_part", "is_active")

    def search(self, queryset: QuerySet[MailAlias], name: str, value: str) -> QuerySet[MailAlias]:
        return queryset.filter(
            Q(source_local_part__icontains=value) | Q(destinations__icontains=value) | Q(domain__name__icontains=value)
        )


class MailRelayFilterSet(NetBoxModelFilterSet):
    auth_type: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=RelayAuthChoices)

    class Meta:
        model = MailRelay
        fields: tuple[str, ...] = ("id", "name", "upstream_host", "upstream_port", "use_tls", "service_instance_id")

    def search(self, queryset: QuerySet[MailRelay], name: str, value: str) -> QuerySet[MailRelay]:
        return queryset.filter(Q(name__icontains=value) | Q(upstream_host__icontains=value))
