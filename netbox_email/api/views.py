# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING

from netbox.api.viewsets import NetBoxModelViewSet

from .. import filtersets
from ..models import MailAlias, Mailbox, MailDomain, MailRelay
from .serializers import (
    MailAliasSerializer,
    MailboxSerializer,
    MailDomainSerializer,
    MailRelaySerializer,
)

if TYPE_CHECKING:
    from django.db.models import QuerySet
    from rest_framework.serializers import BaseSerializer


class MailDomainViewSet(NetBoxModelViewSet):
    queryset: QuerySet[MailDomain] = MailDomain.objects.prefetch_related("service_instance", "tenant", "tags")
    serializer_class: type[BaseSerializer] | None = MailDomainSerializer
    filterset_class = filtersets.MailDomainFilterSet


class MailboxViewSet(NetBoxModelViewSet):
    queryset: QuerySet[Mailbox] = Mailbox.objects.prefetch_related("domain", "tags")
    serializer_class: type[BaseSerializer] | None = MailboxSerializer
    filterset_class = filtersets.MailboxFilterSet


class MailAliasViewSet(NetBoxModelViewSet):
    queryset: QuerySet[MailAlias] = MailAlias.objects.prefetch_related("domain", "tags")
    serializer_class: type[BaseSerializer] | None = MailAliasSerializer
    filterset_class = filtersets.MailAliasFilterSet


class MailRelayViewSet(NetBoxModelViewSet):
    queryset: QuerySet[MailRelay] = MailRelay.objects.prefetch_related("service_instance", "tags")
    serializer_class: type[BaseSerializer] | None = MailRelaySerializer
    filterset_class = filtersets.MailRelayFilterSet
