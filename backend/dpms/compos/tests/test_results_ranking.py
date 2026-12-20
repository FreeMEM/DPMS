"""The big screen ranks productions exactly as the published results do."""

import pytest
from django.contrib.auth.models import Group
from django.utils import timezone
from rest_framework.test import APIClient

from dpms.compos.models import Compo, Edition, HasCompo, Production, Vote, VotingConfiguration
from dpms.users.models import User

pytestmark = pytest.mark.django_db

n_users = 0


def make_user():
    global n_users
    n_users += 1
    return User.objects.create_user(email=f"r{n_users}@example.com", password="x", username=f"r{n_users}")


def setup_party(voting_mode, **weights):
    org = make_user()
    org.groups.add(Group.objects.get(name="DPMS Admins"))
    edition = Edition.objects.create(title="Party", description="", uploaded_by=org)
    VotingConfiguration.objects.create(
        edition=edition, voting_mode=voting_mode, results_published=True, **weights
    )
    compo = Compo.objects.create(name="Demo", description="", created_by=org)
    has_compo = HasCompo.objects.create(edition=edition, compo=compo, start=timezone.now(), created_by=org)

    def production(title, public, jury=()):
        prod = Production.objects.create(title=title, authors="a", uploaded_by=org, edition=edition, compo=compo)
        for score in public:
            Vote.objects.create(user=make_user(), production=prod, score=score)
        for score in jury:
            Vote.objects.create(user=make_user(), production=prod, score=score, is_jury_vote=True)

    return edition, has_compo, production


def stage_and_web(edition, has_compo):
    client = APIClient()
    stage = client.get(f"/api/stagerunner-data/results/{has_compo.pk}/").json()["results"]
    web = client.get(f"/api/voting-results/edition_results/?edition={edition.pk}").json()["all_results"]
    return (
        [(r["production"]["title"], r["score"]) for r in stage],
        [(r["production_title"], r["final_score"]) for r in web],
    )


def test_many_low_votes_do_not_beat_a_few_high_ones():
    edition, has_compo, production = setup_party("public")
    production("Popular", [5] * 6)  # sum 30, average 5
    production("Best", [10, 9])  # sum 19, average 9.5
    stage, web = stage_and_web(edition, has_compo)
    assert stage == web == [("Best", 9.5), ("Popular", 5.0)]


def test_mixed_mode_weights_public_and_jury_like_the_web():
    edition, has_compo, production = setup_party("mixed", public_weight=30, jury_weight=70)
    production("Crowd", [10, 10, 10], jury=[4])  # 0.3*10 + 0.7*4 = 5.8
    production("Jury", [5], jury=[9, 9])  # 0.3*5 + 0.7*9 = 7.8
    production("Nobody", [])
    stage, web = stage_and_web(edition, has_compo)
    assert stage == web == [("Jury", 7.8), ("Crowd", 5.8), ("Nobody", 0.0)]


def test_jury_mode_ignores_public_votes():
    edition, has_compo, production = setup_party("jury")
    production("Loud", [10, 10, 10], jury=[3])
    production("Quiet", [1], jury=[8])
    stage, web = stage_and_web(edition, has_compo)
    assert stage == web == [("Quiet", 8.0), ("Loud", 3.0)]
