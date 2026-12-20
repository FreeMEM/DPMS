"""Only organizers can verify attendees or see who is verified."""

from datetime import timedelta

import pytest
from django.contrib.auth.models import Group
from django.utils import timezone
from rest_framework.test import APIClient

from dpms.compos.models import (
    AttendeeVerification,
    Compo,
    Edition,
    Production,
    VotingConfiguration,
    VotingPeriod,
)
from dpms.users.models import User

pytestmark = pytest.mark.django_db


def make_user(name, admin=False):
    user = User.objects.create_user(email=f"{name}@example.com", password="x", username=name)
    if admin:
        user.groups.add(Group.objects.get(name="DPMS Admins"))
    return user


def client_for(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture
def party():
    org = make_user("org", admin=True)
    edition = Edition.objects.create(title="Party", description="", uploaded_by=org)
    VotingConfiguration.objects.create(edition=edition, access_mode="manual")
    now = timezone.now()
    VotingPeriod.objects.create(
        edition=edition, start_date=now - timedelta(hours=1), end_date=now + timedelta(hours=1)
    )
    compo = Compo.objects.create(name="Demo", description="", created_by=org)
    production = Production.objects.create(
        title="P", authors="a", uploaded_by=org, edition=edition, compo=compo
    )
    scener = make_user("scener")
    other = make_user("other")
    AttendeeVerification.objects.create(user=other, edition=edition, is_verified=True)
    return {"org": org, "edition": edition, "production": production, "scener": scener, "other": other}


def verify(client, user, edition):
    return client.post(
        "/api/attendee-verification/",
        {"user": user.pk, "edition": edition.pk, "is_verified": True, "verification_method": "manual"},
        format="json",
    )


def test_attendee_cannot_verify_themselves_nor_vote(party):
    client = client_for(party["scener"])
    assert verify(client, party["scener"], party["edition"]).status_code == 403
    assert not AttendeeVerification.objects.filter(user=party["scener"]).exists()
    r = client.post("/api/votes/", {"production": party["production"].pk, "score": 10}, format="json")
    assert r.status_code in (400, 403), r.content


def test_attendee_cannot_verify_someone_else(party):
    assert verify(client_for(party["scener"]), party["org"], party["edition"]).status_code == 403


def test_attendee_cannot_list_or_read_verifications(party):
    client = client_for(party["scener"])
    assert client.get("/api/attendee-verification/").status_code == 403
    pk = AttendeeVerification.objects.get(user=party["other"]).pk
    assert client.get(f"/api/attendee-verification/{pk}/").status_code == 403
    assert client.patch(f"/api/attendee-verification/{pk}/", {"is_verified": False}, format="json").status_code == 403
    assert client.delete(f"/api/attendee-verification/{pk}/").status_code == 403


def test_anonymous_gets_nothing(party):
    assert APIClient().get("/api/attendee-verification/").status_code in (401, 403)


def test_organizer_can_verify_and_list(party):
    client = client_for(party["org"])
    r = verify(client, party["scener"], party["edition"])
    assert r.status_code == 201, r.content
    v = AttendeeVerification.objects.get(user=party["scener"])
    assert v.is_verified and v.verified_by == party["org"]
    r = client.get(f"/api/attendee-verification/?edition={party['edition'].pk}")
    assert r.status_code == 200
    data = r.json()
    rows = data["results"] if isinstance(data, dict) else data
    assert len(rows) == 2
