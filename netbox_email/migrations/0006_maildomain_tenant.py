# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored migration; the gate verifies it with `makemigrations netbox_email --check --dry-run`.
# Adds MailDomain.tenant: the customer a domain's mail is for (batch 5, card 593).
from __future__ import annotations

from typing import TYPE_CHECKING

import django.db.models.deletion
from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [
        ("netbox_email", "0005_maildomain_catchall_address"),
        ("tenancy", "__first__"),
    ]

    operations: list[Operation] = [
        migrations.AddField(
            model_name="maildomain",
            name="tenant",
            field=models.ForeignKey(
                blank=True,
                help_text="The customer this domain's mail is for, so its mailboxes can be counted per customer.",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="mail_domains",
                to="tenancy.tenant",
                verbose_name="tenant",
            ),
        ),
    ]
