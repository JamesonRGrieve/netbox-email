# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING

from netbox.views import generic

from . import filtersets, forms, models, tables
from .detail import GenericDetailView

if TYPE_CHECKING:
    from django.db.models import QuerySet


class MailDomainView(GenericDetailView):
    queryset: QuerySet[models.MailDomain] = models.MailDomain.objects.all()


class MailDomainListView(generic.ObjectListView):
    queryset: QuerySet[models.MailDomain] = models.MailDomain.objects.all()
    table = tables.MailDomainTable
    filterset = filtersets.MailDomainFilterSet
    filterset_form = forms.MailDomainFilterForm


class MailDomainEditView(generic.ObjectEditView):
    queryset: QuerySet[models.MailDomain] = models.MailDomain.objects.all()
    form = forms.MailDomainForm


class MailDomainDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.MailDomain] = models.MailDomain.objects.all()


class MailDomainBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.MailDomain] = models.MailDomain.objects.all()
    table = tables.MailDomainTable


class MailboxView(GenericDetailView):
    queryset: QuerySet[models.Mailbox] = models.Mailbox.objects.all()


class MailboxListView(generic.ObjectListView):
    queryset: QuerySet[models.Mailbox] = models.Mailbox.objects.all()
    table = tables.MailboxTable
    filterset = filtersets.MailboxFilterSet
    filterset_form = forms.MailboxFilterForm


class MailboxEditView(generic.ObjectEditView):
    queryset: QuerySet[models.Mailbox] = models.Mailbox.objects.all()
    form = forms.MailboxForm


class MailboxDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.Mailbox] = models.Mailbox.objects.all()


class MailboxBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.Mailbox] = models.Mailbox.objects.all()
    table = tables.MailboxTable


class MailAliasView(GenericDetailView):
    queryset: QuerySet[models.MailAlias] = models.MailAlias.objects.all()


class MailAliasListView(generic.ObjectListView):
    queryset: QuerySet[models.MailAlias] = models.MailAlias.objects.all()
    table = tables.MailAliasTable
    filterset = filtersets.MailAliasFilterSet
    filterset_form = forms.MailAliasFilterForm


class MailAliasEditView(generic.ObjectEditView):
    queryset: QuerySet[models.MailAlias] = models.MailAlias.objects.all()
    form = forms.MailAliasForm


class MailAliasDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.MailAlias] = models.MailAlias.objects.all()


class MailAliasBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.MailAlias] = models.MailAlias.objects.all()
    table = tables.MailAliasTable


class MailRelayView(GenericDetailView):
    queryset: QuerySet[models.MailRelay] = models.MailRelay.objects.all()


class MailRelayListView(generic.ObjectListView):
    queryset: QuerySet[models.MailRelay] = models.MailRelay.objects.all()
    table = tables.MailRelayTable
    filterset = filtersets.MailRelayFilterSet
    filterset_form = forms.MailRelayFilterForm


class MailRelayEditView(generic.ObjectEditView):
    queryset: QuerySet[models.MailRelay] = models.MailRelay.objects.all()
    form = forms.MailRelayForm


class MailRelayDeleteView(generic.ObjectDeleteView):
    queryset: QuerySet[models.MailRelay] = models.MailRelay.objects.all()


class MailRelayBulkDeleteView(generic.BulkDeleteView):
    queryset: QuerySet[models.MailRelay] = models.MailRelay.objects.all()
    table = tables.MailRelayTable
