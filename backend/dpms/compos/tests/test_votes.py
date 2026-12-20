"""Editing a vote: only score and comment, with the same checks as when voting."""

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from dpms.compos.models import (
    Compo,
    Edition,
    Production,
    Vote,
    VotingConfiguration,
    VotingPeriod,
)
from dpms.users.models import User

pytestmark = pytest.mark.django_db


def make_user(email):
    return User.objects.create_user(email=email, password="x", username=email.split("@")[0])


@pytest.fixture
def setup():
    owner = make_user("org@example.com")
    voter = make_user("voter@example.com")
    other = make_user("other@example.com")
    edition = Edition.objects.create(title="Party", description="", uploaded_by=owner)
    compo = Compo.objects.create(name="Demo", description="", created_by=owner)
    VotingConfiguration.objects.create(edition=edition)
    now = timezone.now()
    period = VotingPeriod.objects.create(
        edition=edition,
        start_date=now - timedelta(hours=1),
        end_date=now + timedelta(hours=1),
    )
    prod_a = Production.objects.create(
        title="A", authors="a", uploaded_by=owner, edition=edition, compo=compo
    )
    prod_b = Production.objects.create(
        title="B", authors="b", uploaded_by=owner, edition=edition, compo=compo
    )
    vote = Vote.objects.create(user=voter, production=prod_a, score=5)
    client = APIClient()
    client.force_authenticate(voter)
    return {
        "client": client,
        "vote": vote,
        "period": period,
        "voter": voter,
        "other": other,
        "prod_b": prod_b,
    }


def url(vote):
    return f"/api/votes/{vote.pk}/"


def test_patch_score_with_open_voting_changes_score(setup):
    r = setup["client"].patch(url(setup["vote"]), {"score": 8}, format="json")
    assert r.status_code == 200, r.content
    setup["vote"].refresh_from_db()
    assert setup["vote"].score == 8


def test_patch_score_with_closed_voting_is_rejected(setup):
    period = setup["period"]
    period.end_date = timezone.now() - timedelta(minutes=1)
    period.save()
    r = setup["client"].patch(url(setup["vote"]), {"score": 8}, format="json")
    assert r.status_code == 400, r.content
    setup["vote"].refresh_from_db()
    assert setup["vote"].score == 5


def test_put_with_closed_voting_is_rejected(setup):
    period = setup["period"]
    period.is_active = False
    period.save()
    vote = setup["vote"]
    r = setup["client"].put(
        url(vote), {"production": vote.production_id, "score": 8, "comment": "x"}, format="json"
    )
    assert r.status_code == 400, r.content
    setup["vote"].refresh_from_db()
    assert setup["vote"].score == 5


def test_patch_cannot_change_user_or_production(setup):
    vote = setup["vote"]
    r = setup["client"].patch(
        url(vote),
        {"score": 7, "user": setup["other"].pk, "production": setup["prod_b"].pk, "is_jury_vote": True},
        format="json",
    )
    assert r.status_code == 200, r.content
    vote.refresh_from_db()
    assert vote.score == 7
    assert vote.user_id == setup["voter"].pk
    assert vote.production_id != setup["prod_b"].pk
    assert vote.is_jury_vote is False


def test_patch_comment_keeps_score(setup):
    r = setup["client"].patch(url(setup["vote"]), {"comment": "great"}, format="json")
    assert r.status_code == 200, r.content
    setup["vote"].refresh_from_db()
    assert setup["vote"].comment == "great"
    assert setup["vote"].score == 5
