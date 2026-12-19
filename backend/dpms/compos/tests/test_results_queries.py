"""Results and gallery: same data, and a fixed number of queries however many rows."""

import pytest
from django.contrib.auth.models import Group
from django.db import connection
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from dpms.compos.models import (
    Compo,
    Edition,
    File,
    GalleryImage,
    HasCompo,
    Production,
    Vote,
)
from dpms.users.models import User

pytestmark = pytest.mark.django_db

n_users = 0


def make_user():
    global n_users
    n_users += 1
    return User.objects.create_user(
        email=f"u{n_users}@example.com", password="x", username=f"u{n_users}"
    )


@pytest.fixture
def owner():
    return make_user()


@pytest.fixture
def has_compo(owner):
    edition = Edition.objects.create(title="Party", description="", uploaded_by=owner)
    compo = Compo.objects.create(name="Demo", description="", created_by=owner)
    from django.utils import timezone

    return HasCompo.objects.create(
        edition=edition, compo=compo, start=timezone.now(), created_by=owner
    )


def add_production(has_compo, owner, title, scores, video=False):
    prod = Production.objects.create(
        title=title,
        authors=f"by {title}",
        uploaded_by=owner,
        edition=has_compo.edition,
        compo=has_compo.compo,
    )
    for score in scores:
        Vote.objects.create(user=make_user(), production=prod, score=score)
    if video:
        prod.files.add(
            File.objects.create(
                title="v", uploaded_by=owner, original_filename="demo.mp4", file="files/demo.mp4"
            ),
            File.objects.create(
                title="old",
                uploaded_by=owner,
                original_filename="old.webm",
                file="files/old.webm",
                is_deleted=True,
            ),
        )
    return prod


def get_results(has_compo):
    # As an organizer: without a session only the revealed positions come back
    # (see test_results_reveal.py).
    admin = make_user()
    admin.groups.add(Group.objects.get(name="DPMS Admins"))
    client = APIClient()
    client.force_authenticate(admin)
    with CaptureQueriesContext(connection) as ctx:
        r = client.get(f"/api/stagerunner-data/results/{has_compo.pk}/")
    assert r.status_code == 200, r.content
    return r.json(), len(ctx.captured_queries)


def test_compo_results_scores_positions_and_video(has_compo, owner):
    add_production(has_compo, owner, "Low", [2, 3])
    add_production(has_compo, owner, "High", [9, 8, 10], video=True)
    add_production(has_compo, owner, "None", [])

    data, _ = get_results(has_compo)

    rows = [(r["position"], r["production"]["title"], r["score"], r["votes_count"]) for r in data["results"]]
    assert rows == [(1, "High", 27.0, 3), (2, "Low", 5.0, 2), (3, "None", 0.0, 0)]
    assert data["total_count"] == 3
    high = data["results"][0]["production"]
    assert high["video_url"].endswith("files/demo.mp4")
    assert data["results"][1]["production"]["video_url"] is None


def test_compo_results_query_count_does_not_grow(has_compo, owner):
    add_production(has_compo, owner, "P1", [5], video=True)
    _, one = get_results(has_compo)
    for i in range(5):
        add_production(has_compo, owner, f"P{i + 2}", [4, 6], video=True)
    _, six = get_results(has_compo)
    assert six == one


def make_edition(owner, title):
    return Edition.objects.create(title=title, description="", uploaded_by=owner)


def add_images(edition, owner, n, **kw):
    for i in range(n):
        GalleryImage.objects.create(
            edition=edition, uploaded_by=owner, image=f"gallery/{edition.pk}-{i}.jpg", **kw
        )


def get_editions(owner):
    client = APIClient()
    client.force_authenticate(owner)
    with CaptureQueriesContext(connection) as ctx:
        r = client.get("/api/gallery/editions_with_images/")
    assert r.status_code == 200, r.content
    return r.json(), len(ctx.captured_queries)


def test_editions_with_images_counts_only_public_active_images(owner):
    a = make_edition(owner, "A")
    b = make_edition(owner, "B")
    c = make_edition(owner, "C")
    add_images(a, owner, 3)
    add_images(a, owner, 2, public=False)
    add_images(a, owner, 1, is_deleted=True)
    add_images(b, owner, 1)
    add_images(c, owner, 2, is_active=False)

    data, _ = get_editions(owner)

    counts = {e["title"]: e["image_count"] for e in data}
    assert counts == {"A": 3, "B": 1}


def test_editions_with_images_query_count_does_not_grow(owner):
    add_images(make_edition(owner, "E0"), owner, 2)
    _, one = get_editions(owner)
    for i in range(5):
        add_images(make_edition(owner, f"E{i + 1}"), owner, 2)
    data, six = get_editions(owner)
    assert len(data) == 6
    assert six == one
