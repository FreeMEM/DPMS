"""The big screen only gets the results already revealed; public GETs do not write."""

import pytest
from django.contrib.auth.models import Group
from django.utils import timezone
from rest_framework.test import APIClient

from dpms.compos.models import (
    Compo,
    Edition,
    HasCompo,
    Production,
    StageControl,
    StageRunnerConfig,
    StageSlide,
    Vote,
    VotingConfiguration,
)
from dpms.users.models import User

pytestmark = pytest.mark.django_db

n_users = 0


def make_user(admin=False):
    global n_users
    n_users += 1
    user = User.objects.create_user(email=f"u{n_users}@example.com", password="x", username=f"u{n_users}")
    if admin:
        user.groups.add(Group.objects.get(name="DPMS Admins"))
    return user


@pytest.fixture
def stage():
    org = make_user(admin=True)
    edition = Edition.objects.create(title="Party", description="", uploaded_by=org)
    voting = VotingConfiguration.objects.create(edition=edition)
    compo = Compo.objects.create(name="Demo", description="", created_by=org)
    has_compo = HasCompo.objects.create(edition=edition, compo=compo, start=timezone.now(), created_by=org)
    other_compo = HasCompo.objects.create(
        edition=edition,
        compo=Compo.objects.create(name="Music", description="", created_by=org),
        start=timezone.now(),
        created_by=org,
    )
    # Five productions; total scores 50, 40, 30, 20, 10 -> positions 1..5
    for i, title in enumerate(["First", "Second", "Third", "Fourth", "Fifth"]):
        prod = Production.objects.create(
            title=title, authors="a", uploaded_by=org, edition=edition, compo=compo
        )
        for _ in range(5 - i):
            Vote.objects.create(user=make_user(), production=prod, score=10)
    config = StageRunnerConfig.objects.create(edition=edition)
    slide = StageSlide.objects.create(config=config, name="Results", slide_type="results_live", has_compo=has_compo)
    control = StageControl.objects.create(config=config, current_slide=slide)
    return {
        "org": org,
        "voting": voting,
        "has_compo": has_compo,
        "other_compo": other_compo,
        "config": config,
        "slide": slide,
        "control": control,
    }


def results(has_compo, user=None):
    client = APIClient()
    if user:
        client.force_authenticate(user)
    r = client.get(f"/api/stagerunner-data/results/{has_compo.pk}/")
    assert r.status_code == 200, r.content
    data = r.json()
    return [(x["position"], x["production"]["title"]) for x in data["results"]], data["total_count"]


def reveal(stage, n):
    stage["control"].revealed_positions = n
    stage["control"].save()


def test_public_gets_nothing_before_any_reveal(stage):
    assert results(stage["has_compo"]) == ([], 5)


def test_public_gets_only_the_revealed_positions_from_the_last_one_up(stage):
    reveal(stage, 2)
    assert results(stage["has_compo"]) == ([(4, "Fourth"), (5, "Fifth")], 5)
    reveal(stage, 5)
    assert results(stage["has_compo"])[0] == [
        (1, "First"), (2, "Second"), (3, "Third"), (4, "Fourth"), (5, "Fifth")
    ]


def test_reveal_only_counts_for_the_compo_on_screen(stage):
    reveal(stage, 3)
    stage["slide"].has_compo = stage["other_compo"]
    stage["slide"].save()
    assert results(stage["has_compo"]) == ([], 5)


def test_reveal_only_counts_on_a_results_slide(stage):
    reveal(stage, 3)
    stage["slide"].slide_type = "compo_intro"
    stage["slide"].save()
    assert results(stage["has_compo"]) == ([], 5)


def test_published_results_are_public(stage):
    stage["voting"].results_published = True
    stage["voting"].save()
    assert len(results(stage["has_compo"])[0]) == 5


def test_organizers_always_see_everything(stage):
    assert len(results(stage["has_compo"], stage["org"])[0]) == 5
    scener = make_user()
    assert results(stage["has_compo"], scener) == ([], 5)


def test_by_config_public_get_does_not_write(stage):
    stage["control"].delete()
    r = APIClient().get(f"/api/stage-control/by-config/?config={stage['config'].pk}")
    assert r.status_code == 200, r.content
    assert r.json()["revealed_positions"] == 0
    assert not StageControl.objects.filter(config=stage["config"]).exists()


def test_by_config_organizer_creates_the_control(stage):
    stage["control"].delete()
    client = APIClient()
    client.force_authenticate(stage["org"])
    r = client.get(f"/api/stage-control/by-config/?config={stage['config'].pk}")
    assert r.status_code == 200, r.content
    assert StageControl.objects.filter(config=stage["config"]).exists()


@pytest.mark.parametrize("config", ["999999", "abc"])
def test_by_config_unknown_or_bad_config(config):
    r = APIClient().get(f"/api/stage-control/by-config/?config={config}")
    assert r.status_code in (400, 404)


def test_full_state_public_get_does_not_write(stage):
    stage["control"].delete()
    r = APIClient().get(f"/api/stagerunner-config/{stage['config'].pk}/full-state/")
    assert r.status_code == 200, r.content
    assert not StageControl.objects.filter(config=stage["config"]).exists()


def test_creating_a_config_creates_its_control(stage):
    edition = Edition.objects.create(title="Next", description="", uploaded_by=stage["org"])
    client = APIClient()
    client.force_authenticate(stage["org"])
    r = client.post("/api/stagerunner-config/", {"edition": edition.pk}, format="json")
    assert r.status_code == 201, r.content
    assert StageControl.objects.filter(config__edition=edition).exists()
