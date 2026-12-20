"""Attendance codes, jury, voting configuration and edition compos: organizers only."""

from datetime import timedelta

import pytest
from django.contrib.auth.models import Group
from django.utils import timezone
from rest_framework.test import APIClient

from dpms.compos.models import (
    AttendanceCode,
    AttendeeVerification,
    Compo,
    Edition,
    HasCompo,
    JuryMember,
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


def client_for(user=None):
    client = APIClient()
    if user:
        client.force_authenticate(user)
    return client


@pytest.fixture
def party():
    org = make_user("org", admin=True)
    edition = Edition.objects.create(title="Party", description="", uploaded_by=org)
    other_edition = Edition.objects.create(title="Next", description="", uploaded_by=org)
    config = VotingConfiguration.objects.create(edition=edition, access_mode="code", voting_mode="mixed")
    now = timezone.now()
    VotingPeriod.objects.create(
        edition=edition, start_date=now - timedelta(hours=1), end_date=now + timedelta(hours=1)
    )
    compo = Compo.objects.create(name="Demo", description="", created_by=org)
    code = AttendanceCode.objects.create(code="PARTY-0001", edition=edition)
    scener = make_user("scener")
    juror = make_user("juror")
    jury = JuryMember.objects.create(user=juror, edition=edition)
    jury.compos.add(compo)
    return {
        "org": org, "edition": edition, "other_edition": other_edition, "config": config,
        "compo": compo, "code": code, "scener": scener, "juror": juror, "jury": jury,
    }


# Attendance codes

def test_attendee_cannot_list_read_or_create_codes(party):
    client = client_for(party["scener"])
    assert client.get(f"/api/attendance-codes/?edition={party['edition'].pk}&is_used=false").status_code == 403
    assert client.get(f"/api/attendance-codes/{party['code'].pk}/").status_code == 403
    r = client.post("/api/attendance-codes/", {"code": "MINE-1", "edition": party["edition"].pk}, format="json")
    assert r.status_code == 403
    assert not AttendanceCode.objects.filter(code="MINE-1").exists()
    assert client.post("/api/attendance-codes/generate/", {"edition_id": party["edition"].pk, "quantity": 5}, format="json").status_code == 403
    assert client.get(f"/api/attendance-codes/export/?edition={party['edition'].pk}").status_code == 403


def test_attendee_can_still_redeem_their_code(party):
    r = client_for(party["scener"]).post("/api/attendance-codes/use/", {"code": "PARTY-0001", "edition_id": party["edition"].pk}, format="json")
    assert r.status_code in (200, 201), r.content
    assert AttendeeVerification.objects.filter(user=party["scener"], edition=party["edition"], is_verified=True).exists()


def test_organizer_manages_codes(party):
    client = client_for(party["org"])
    assert client.get(f"/api/attendance-codes/?edition={party['edition'].pk}").status_code == 200
    assert client.post("/api/attendance-codes/generate/", {"edition_id": party["edition"].pk, "quantity": 3}, format="json").status_code == 201


# Jury

def test_attendee_cannot_make_themselves_jury(party):
    client = client_for(party["scener"])
    r = client.post("/api/jury-members/", {"user": party["scener"].pk, "edition": party["edition"].pk, "compos": [party["compo"].pk]}, format="json")
    assert r.status_code == 403
    assert not JuryMember.objects.filter(user=party["scener"]).exists()


def test_juror_reads_own_membership_but_cannot_change_it(party):
    client = client_for(party["juror"])
    assert client.get("/api/jury-members/").status_code == 200
    assert client.get(f"/api/jury-members/{party['jury'].pk}/voting_progress/").status_code == 200
    assert client.patch(f"/api/jury-members/{party['jury'].pk}/", {"notes": "x"}, format="json").status_code == 403
    assert client.delete(f"/api/jury-members/{party['jury'].pk}/").status_code == 403


def test_organizer_adds_jury(party):
    r = client_for(party["org"]).post(
        "/api/jury-members/", {"user": party["scener"].pk, "edition": party["edition"].pk, "compos": [party["compo"].pk]}, format="json"
    )
    assert r.status_code == 201, r.content


# Voting configuration

def test_attendee_reads_config_but_cannot_create_or_change_it(party):
    client = client_for(party["scener"])
    assert client.get(f"/api/voting-config/?edition={party['edition'].pk}").status_code == 200
    r = client.post("/api/voting-config/", {"edition": party["other_edition"].pk, "results_published": True}, format="json")
    assert r.status_code == 403
    assert not VotingConfiguration.objects.filter(edition=party["other_edition"]).exists()
    assert client.patch(f"/api/voting-config/{party['config'].pk}/", {"results_published": True}, format="json").status_code == 403
    assert client.post(f"/api/voting-config/{party['config'].pk}/publish_results/").status_code == 403


def test_organizer_creates_config(party):
    r = client_for(party["org"]).post("/api/voting-config/", {"edition": party["other_edition"].pk}, format="json")
    assert r.status_code == 201, r.content


# Compos of an edition

def test_attendee_cannot_add_compos_to_an_edition(party):
    client = client_for(party["scener"])
    r = client.post("/api/hascompos/", {"edition": party["edition"].pk, "compo": party["compo"].pk, "start": timezone.now().isoformat()}, format="json")
    assert r.status_code == 403
    assert not HasCompo.objects.exists()
    assert client_for().get("/api/hascompos/").status_code == 200


def test_organizer_adds_compos_to_an_edition(party):
    r = client_for(party["org"]).post(
        "/api/hascompos/", {"edition": party["edition"].pk, "compo": party["compo"].pk, "start": timezone.now().isoformat()}, format="json"
    )
    assert r.status_code == 201, r.content
