"""hardware photos

Turntables and guitars had no picture, the shop showed an empty plate.
Now they point to studio renders of the same 3d models the builder uses

Revision ID: 5b1e0a7c4d21
Revises: d789c00bb1fe
Create Date: 2026-12-19 07:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "5b1e0a7c4d21"
down_revision: str | Sequence[str] | None = "d789c00bb1fe"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PHOTOS = {
    "TT-BELT-01": "turntable-belt",
    "TT-DD-01": "turntable-direct",
    "TT-DD-PRO": "turntable-hero",
    "GT-SC-01": "electric-singlecut",
    "GT-OF-01": "electric-offset",
    "GT-DC-01": "electric-doublecut",
    "AC-DN-01": "acoustic-dreadnought",
    "AC-CN-01": "acoustic-concert",
}

_set = sa.text("UPDATE products SET image_url = :url WHERE sku = :sku AND image_url IS NULL")
_unset = sa.text("UPDATE products SET image_url = NULL WHERE sku = :sku AND image_url = :url")


def upgrade() -> None:
    for sku, name in PHOTOS.items():
        op.execute(_set.bindparams(sku=sku, url=f"/products/{name}.webp"))


def downgrade() -> None:
    for sku, name in PHOTOS.items():
        op.execute(_unset.bindparams(sku=sku, url=f"/products/{name}.webp"))
