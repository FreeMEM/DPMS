"""Redeeming an attendance code and checking your own verification."""

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from dpms.compos.models import (
    AttendanceCode,
    Compo,
    Edition,
    Production,
    Vote,
    VotingConfiguration,
    VotingPeriod,
)
from dpms.users.models import User

pytestmark = pytest.mark.django_db


def make_user(name):
    return User.objects.create_user(email=f"{name}@example.com", password="x", username=name)


@pytest.fixture
def party():
    org = make_user("org")
    edition = Edition.objects.create(title="Party", description="", uploaded_by=org)
    other_edition = Edition.objects.create(title="Other", description="", uploaded_by=org)
    VotingConfiguration.objects.create(edition=edition, access_mode="code")
    now = timezone.now()
    VotingPeriod.objects.create(
        edition=edition, start_date=now - timedelta(hours=1), end_date=now + timedelta(hours=1)
    )
    compo = Compo.objects.create(name="Demo", description="", created_by=org)
    production = Production.objects.create(
        title="P", authors="a", uploaded_by=org, edition=edition, compo=compo
    )
    AttendanceCode.objects.create(code="PARTY-0001", edition=edition)
    AttendanceCode.objects.create(code="OTHER-0001", edition=other_edition)
    scener = make_user("scener")
    client = APIClient()
    client.force_authenticate(scener)
    return {"client": client, "edition": edition, "production": production, "scener": scener}


def me(party):
    r = party["client"].get(f"/api/attendee-verification/me/?edition={party['edition'].pk}")
    assert r.status_code == 200, r.content
    return r.json()["is_verified"]


def use(party, code):
    return party["client"].post("/api/attendance-codes/use/", {"code": code}, format="json")


def vote(party):
    return party["client"].post(
        "/api/votes/", {"production": party["production"].pk, "score": 7}, format="json"
    )


def test_me_without_edition_is_rejected(party):
    assert party["client"].get("/api/attendee-verification/me/").status_code == 400
    assert party["client"].get("/api/attendee-verification/me/?edition=x").status_code == 400


def test_me_needs_a_session(party):
    r = APIClient().get(f"/api/attendee-verification/me/?edition={party['edition'].pk}")
    assert r.status_code in (401, 403)


def test_redeeming_a_code_lets_you_vote(party):
    assert me(party) is False
    assert vote(party).status_code == 400

    r = use(party, "PARTY-0001")
    assert r.status_code == 200, r.content

    assert me(party) is True
    assert vote(party).status_code == 201
    assert Vote.objects.filter(user=party["scener"]).count() == 1


def test_used_code_is_rejected(party):
    assert use(party, "PARTY-0001").status_code == 200
    other = make_user("other")
    client = APIClient()
    client.force_authenticate(other)
    r = client.post("/api/attendance-codes/use/", {"code": "PARTY-0001"}, format="json")
    assert r.status_code == 400
    assert r.json()["code"] == ["Code already used"]


def test_invalid_code_is_rejected(party):
    r = use(party, "NOPE")
    assert r.status_code == 400
    assert r.json()["code"] == ["Invalid code"]
    assert me(party) is False


def test_code_of_another_edition_does_not_verify_this_one(party):
    assert use(party, "OTHER-0001").status_code == 200
    assert me(party) is False
